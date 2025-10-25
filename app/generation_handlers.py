from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
import app.keyboards as kb
import app.classes as cl
from app.services.generation_service import GenerationService
from context.text import (
    image_generation_instructions, send_text_prompt, waiting_generation, generation_no_result,
    generation_failed_image, generation_failed_video, insufficient_balance
)
from app.utils.formatting import format_markdown
from config import ADMIN_IDS
from PIL import Image
from io import BytesIO

generation_router = Router()
service = GenerationService()

@generation_router.callback_query(F.data == "generate")
async def generate_callback_handler(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer("Выберите действие:", reply_markup=kb.get_generation_keyboard_with_prices())

@generation_router.callback_query(F.data == "generate_image")
async def generate_image_callback_handler(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await callback.message.answer(image_generation_instructions)
    await state.set_state(cl.GenerationStates.waiting_image_prompt)

@generation_router.message(cl.GenerationStates.waiting_image_prompt)
async def handle_image_prompt(message: Message, state: FSMContext):
    user_image = None
    prompt = ""
    if message.photo:
        if not message.caption:
            await message.answer("📷 Отлично! Теперь отправьте текст с описанием того, что нужно сделать с этим изображением.")
            return
        photo = message.photo[-1]
        file_info = await message.bot.get_file(photo.file_id)
        file_bytes = await message.bot.download_file(file_info.file_path)
        user_image = Image.open(BytesIO(file_bytes.read()))
        prompt = message.caption.strip()
    elif message.text:
        prompt = message.text.strip()
    else:
        await message.answer(send_text_prompt)
        return
    waiting = await message.answer(waiting_generation)
    try:
        texts, paths = await service.generate_image_dialog(message.from_user.id, prompt, user_image)
        has_texts = bool(texts)
        has_images = bool(paths)
        if not has_texts and not has_images:
            await message.answer(generation_no_result)
        else:
            if has_texts:
                for t in texts:
                    formatted = format_markdown(t)
                    await message.answer(formatted, parse_mode='HTML', reply_markup=kb.generated_footer_keyboard)
            if has_images:
                for p in paths:
                    try:
                        await message.answer_photo(FSInputFile(p), reply_markup=kb.generated_footer_keyboard)
                    except Exception:
                        await message.answer_document(FSInputFile(p), reply_markup=kb.generated_footer_keyboard)
    except Exception as e:
        msg = str(e)
        if msg.startswith("INSUFFICIENT_BALANCE:image:"):
            _, _, price, balance = msg.split(":")
            await message.answer(insufficient_balance.format(price=price, balance=balance), reply_markup=kb.insufficient_balance_keyboard)
        else:
            await message.answer(generation_failed_image, reply_markup=kb.back_menu_keyboard)
            for admin_id in ADMIN_IDS:
                try:
                    await message.bot.send_message(admin_id, f"[ImageGen Error] user={message.from_user.id}: {msg}")
                except Exception:
                    pass
    try:
        await waiting.delete()
    except Exception:
        pass
    await state.set_state(cl.GenerationStates.waiting_image_prompt)

@generation_router.callback_query(F.data == "generate_video")
async def generate_video_callback_handler(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await callback.message.answer("Опишите видео, которое нужно сгенерировать")
    await state.set_state(cl.GenerationStates.waiting_video_prompt)

@generation_router.message(cl.GenerationStates.waiting_video_prompt)
async def handle_video_prompt(message: Message, state: FSMContext):
    if not message.text:
        await message.answer(send_text_prompt)
        return
    prompt = message.text.strip()
    waiting = await message.answer(waiting_generation)
    try:
        _, video_path = await service.generate_video_dialog(message.from_user.id, prompt)
        if video_path:
            await message.answer_document(FSInputFile(video_path), reply_markup=kb.generated_footer_keyboard)
        else:
            await message.answer(generation_no_result)
    except Exception as e:
        msg = str(e)
        if msg.startswith("INSUFFICIENT_BALANCE:video:"):
            _, _, price, balance = msg.split(":")
            await message.answer(insufficient_balance.format(price=price, balance=balance), reply_markup=kb.insufficient_balance_keyboard)
        else:
            await message.answer(generation_failed_video, reply_markup=kb.back_menu_keyboard)
            for admin_id in ADMIN_IDS:
                try:
                    await message.bot.send_message(admin_id, f"[VideoGen Error] user={message.from_user.id}: {msg}")
                except Exception:
                    pass
    try:
        await waiting.delete()
    except Exception:
        pass
    await state.set_state(cl.GenerationStates.waiting_video_prompt)

@generation_router.callback_query(F.data == "clear_dialog")
async def clear_dialog_callback_handler(callback: CallbackQuery):
    service.clear_dialog(callback.from_user.id)
    await callback.answer("Диалог очищен.")


