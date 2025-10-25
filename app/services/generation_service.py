from typing import List, Tuple, Optional
import os
import time
from io import BytesIO
from PIL import Image
import logging
import math

from database.uow import UnitOfWork
from app.api.genai_client import GenAIClient
from app.services.storage_service import StorageService
from config import (
    FLOAT_PRECISION_EPSILON, MAX_DIALOG_HISTORY,
    DEFAULT_IMAGE_PRICE, DEFAULT_VIDEO_PRICE, CURRENCY_USD, TRANSACTION_DEBIT,
    GENERATION_TYPE_IMAGE, GENERATION_TYPE_VIDEO, ROLE_ASSISTANT, ROLE_USER,
    IMAGE_EXT, VIDEO_EXT
)


class DialogBuilder:
    """Builds dialog context for GenAI from message history.

    Keeps only presentation of history. Data fetching lives in service/UoW to
    avoid hidden side effects here.
    """

    def build(self, history_messages: List[object], new_user_prompt: str) -> List[str]:
        lines: List[str] = []
        for m in history_messages:
            prefix = "User:" if m.role == "user" else ("Assistant:" if m.role == "assistant" else "System:")
            lines.append(f"{prefix} {m.content}")
        lines.append(f"User: {new_user_prompt}")
        return lines


class GenerationService:
    def __init__(self, genai_client: GenAIClient | None = None, storage: StorageService | None = None):
        self.genai = genai_client or GenAIClient()
        self.logger = logging.getLogger(self.__class__.__name__)
        self.storage = storage or StorageService()

    # ---------- Helpers ----------
    def _get_or_create_user_and_settings(self, uow: UnitOfWork, telegram_id: int):
        user = uow.users.get_by_telegram_id(telegram_id)
        if not user:
            user = uow.users.create(telegram_id)
        settings = uow.settings.get_or_create()
        return user, settings

    def _build_dialog(self, uow: UnitOfWork, user_id: int, prompt: str) -> list[str]:
        history = list(reversed(uow.messages.get_recent(user_id, limit=MAX_DIALOG_HISTORY)))
        return DialogBuilder().build(history, prompt)

    def _precheck_balance(self, user, required_amount: float, kind: str):
        if user.balance < required_amount - FLOAT_PRECISION_EPSILON:
            self.logger.info(
                "Insufficient balance pre-check (%s): user_db_id=%s balance=%.2f price=%.2f",
                kind, user.id, user.balance, required_amount
            )
            raise ValueError(f"INSUFFICIENT_BALANCE:{kind}:{required_amount:.2f}:{user.balance:.2f}")
            
    def _persist_assistant_texts(self, uow: UnitOfWork, user_id: int, texts: list[str]) -> None:
        for t in texts:
            uow.messages.add(user_id, "assistant", t)

    def _persist_images(self, telegram_id: int, uow: UnitOfWork, user_id: int, images_bytes: list[bytes]) -> list[str]:
        saved_paths: list[str] = []
        for img_bytes in images_bytes:
            filepath = self.storage.save_user_image(telegram_id, img_bytes, ext="png")
            uow.generations.create(user_id, "image", filepath)
            self.logger.info("Image saved: path=%s", filepath)
            saved_paths.append(filepath)
        return saved_paths

    def _charge(self, uow: UnitOfWork, user, amount: float, reference: str | None):
        if user.balance < amount - FLOAT_PRECISION_EPSILON:
            raise ValueError(f"Insufficient balance: {user.balance:.2f} < {amount:.2f}")

        user.debit(amount)  # теперь принимает float
        uow.transactions.create(user.id, amount, "USD", "debit", reference=reference)
        uow.commit()
        self.logger.info("Balance charged: user_db_id=%s amount=%.2f new_balance=%.2f", user.id, amount, user.balance)

    async def generate_image_dialog(self, telegram_id: int, prompt: str, user_image: Optional[Image.Image] = None) -> Tuple[List[str], List[str]]:
        """Returns (assistant_texts, image_paths). Supports both text-only and image editing."""
        saved_paths: List[str] = []
        texts: List[str] = []
        with UnitOfWork() as uow:
            user, settings = self._get_or_create_user_and_settings(uow, telegram_id)
            uow.messages.add(user.id, "user", prompt)
            self.logger.info("Image gen request: telegram_id=%s user_db_id=%s prompt=%s has_image=%s", 
                           telegram_id, user.id, prompt, user_image is not None)
            dialog = self._build_dialog(uow, user.id, prompt)

            # pre-check balance before hitting API
            # Note: duplicated with handler pre-check by design for defense-in-depth
            self._precheck_balance(user, settings.image_price_usd, "image")

            a_texts, images_bytes = await self.genai.generate_image_with_context(dialog, user_image)
            self.logger.info("Image gen response parts: texts=%d images=%d", len(a_texts), len(images_bytes))
            if a_texts:
                self._persist_assistant_texts(uow, user.id, a_texts)
                texts.extend(a_texts)

            if images_bytes:
                saved_paths = self._persist_images(telegram_id, uow, user.id, images_bytes)

            # Charge if there is any usable output (texts or images)
            if texts or saved_paths:
                # Double-check before debit using exact price
                required = round(settings.image_price_usd, 2)
                if user.balance + FLOAT_PRECISION_EPSILON < required:
                    self.logger.info("Insufficient balance for image: user_db_id=%s balance=%.2f price=%.2f", user.id, user.balance, required)
                    return texts, saved_paths
                ref = saved_paths[0] if saved_paths else None
                self._charge(uow, user, required, reference=ref)
            return texts, saved_paths

    async def generate_video_dialog(
        self,
        telegram_id: int,
        prompt: str,
        aspect_ratio: str | None = None,
        resolution: str | None = None,
        negative_prompt: str | None = None,
        person_generation: str | None = None,
    ) -> Tuple[List[str], str | None]:
        """Returns (assistant_texts, video_path)."""
        with UnitOfWork() as uow:
            user, settings = self._get_or_create_user_and_settings(uow, telegram_id)
            uow.messages.add(user.id, "user", prompt)
            self.logger.info(
                "Video gen request: telegram_id=%s user_db_id=%s prompt=%s",
                telegram_id,
                user.id,
                prompt,
            )
            dialog = self._build_dialog(uow, user.id, prompt)

            # pre-check balance
            # Note: duplicated with handler pre-check by design for defense-in-depth
            self._precheck_balance(user, settings.video_price_usd, "video")

            video_bytes = await self.genai.generate_video_with_context(
                dialog,
                aspect_ratio=aspect_ratio,
                resolution=resolution,
                negative_prompt=negative_prompt,
                person_generation=person_generation,
            )

            outpath = self.storage.save_user_video(telegram_id, video_bytes, ext="mp4")
            uow.generations.create(user.id, "video", outpath)
            self.logger.info("Video saved: path=%s size=%dB", outpath, len(video_bytes))
            # Double-check before debit using exact price
            required = round(settings.video_price_usd, 2)
            if user.balance + FLOAT_PRECISION_EPSILON < required:
                self.logger.info("Insufficient balance for video: user_db_id=%s balance=%.2f price=%.2f", user.id, user.balance, required)
                return [], outpath
            self._charge(uow, user, required, reference=outpath)
            return [], outpath

    def clear_dialog(self, telegram_id: int) -> int:
        with UnitOfWork() as uow:
            user = uow.users.get_by_telegram_id(telegram_id)
            if not user:
                user = uow.users.create(telegram_id)
            deleted = uow.messages.clear_for_user(user.id)
            self.logger.info("Dialog cleared: telegram_id=%s user_db_id=%s deleted=%s", telegram_id, user.id, deleted)
            return deleted


class GenerationServiceSRP:
    def __init__(self, user_repo, message_repo, generation_repo, settings_repo, transaction_repo, genai_client, storage_service):
        self.users = user_repo
        self.messages = message_repo
        self.generations = generation_repo
        self.settings = settings_repo
        self.transactions = transaction_repo
        self.genai = genai_client
        self.storage = storage_service

    async def generate_image(self, telegram_id: int, prompt: str, user_image: Optional[Image.Image] = None) -> Tuple[List[str], List[str]]:
        """Генерирует изображение или редактирует его по тексту и/или фото. Возвращает (assistant_texts, image_paths)."""
        user = self.users.get_by_telegram_id(telegram_id)
        if not user:
            user = self.users.create(telegram_id)
        settings = self.settings.get_or_create()
        self.messages.add(user.id, ROLE_USER, prompt)
        # Собираем историю
        history = list(reversed(self.messages.get_recent(user.id, limit=20)))
        dialog = []
        for m in history:
            prefix = "User:" if m.role == "user" else ("Assistant:" if m.role == "assistant" else "System:")
            dialog.append(f"{prefix} {m.content}")
        dialog.append(f"User: {prompt}")
        # Проверка баланса
        image_price = settings.image_price_usd if settings.image_price_usd is not None else DEFAULT_IMAGE_PRICE
        if user.balance < image_price - FLOAT_PRECISION_EPSILON:
            raise ValueError(f"INSUFFICIENT_BALANCE:image:{image_price:.2f}:{user.balance:.2f}")
        # Генерация
        a_texts, images_bytes = await self.genai.generate_image_with_context(dialog, user_image)
        texts, saved_paths = [], []
        if a_texts:
            for t in a_texts:
                self.messages.add(user.id, ROLE_ASSISTANT, t)
                texts.append(t)
        if images_bytes:
            for img_bytes in images_bytes:
                filepath = self.storage.save_user_image(telegram_id, img_bytes, ext=IMAGE_EXT)
                self.generations.create(user.id, GENERATION_TYPE_IMAGE, filepath)
                saved_paths.append(filepath)
        # Списание баланса
        if texts or saved_paths:
            if user.balance < image_price - FLOAT_PRECISION_EPSILON:
                return texts, saved_paths
            user.debit(image_price)
            self.transactions.create(user.id, image_price, CURRENCY_USD, TRANSACTION_DEBIT, reference=saved_paths[0] if saved_paths else None)
        return texts, saved_paths

    async def generate_video(self, telegram_id: int, prompt: str, aspect_ratio: str | None = None, resolution: str | None = None, negative_prompt: str | None = None, person_generation: str | None = None) -> Tuple[list[str], str | None]:
        user = self.users.get_by_telegram_id(telegram_id)
        if not user:
            user = self.users.create(telegram_id)
        settings = self.settings.get_or_create()
        self.messages.add(user.id, ROLE_USER, prompt)
        history = list(reversed(self.messages.get_recent(user.id, limit=20)))
        dialog = []
        for m in history:
            prefix = "User:" if m.role == "user" else ("Assistant:" if m.role == "assistant" else "System:")
            dialog.append(f"{prefix} {m.content}")
        dialog.append(f"User: {prompt}")
        video_price = settings.video_price_usd if settings.video_price_usd is not None else DEFAULT_VIDEO_PRICE
        if user.balance < video_price - FLOAT_PRECISION_EPSILON:
            raise ValueError(f"INSUFFICIENT_BALANCE:video:{video_price:.2f}:{user.balance:.2f}")
        video_bytes = await self.genai.generate_video_with_context(dialog, aspect_ratio=aspect_ratio, resolution=resolution, negative_prompt=negative_prompt, person_generation=person_generation)
        outpath = self.storage.save_user_video(telegram_id, video_bytes, ext=VIDEO_EXT)
        self.generations.create(user.id, GENERATION_TYPE_VIDEO, outpath)
        if user.balance < video_price - FLOAT_PRECISION_EPSILON:
            return [], outpath
        user.debit(video_price)
        self.transactions.create(user.id, video_price, CURRENCY_USD, TRANSACTION_DEBIT, reference=outpath)
        return [], outpath


