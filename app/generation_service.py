from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
import app.keyboards as kb
import app.classes as cl
from app.services.generation_service import GenerationService
import os
import context.text as txts
from app.utils.formatting import format_markdown

generation_router = Router()
service = GenerationService()

@generation_router.callback_query(F.data == "generate")
async def generate_callback_handler(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer("Выберите действие:", reply_markup=kb.generation_keyboard)

@generation_router.callback_query(F.data == "generate_image")
async def generate_image_callback_handler(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await callback.message.answer("Опишите изображение, которое нужно сгенерировать")
    await state.set_state(cl.GenerationStates.waiting_image_prompt)

@generation_router.message(cl.GenerationStates.waiting_image_prompt)
async def handle_image_prompt(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if not message.text:
        await message.answer(txts.send_text_prompt)
        return
    prompt = message.text.strip()
    waiting = await message.answer(txts.waiting_generation)
    try:
        texts, paths = service.generate_image_dialog(user_id, prompt)
        has_texts = bool(texts)
        has_images = bool(paths)
        if not has_texts and not has_images:
            await message.answer(txts.generation_no_result)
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
                        # fallback to document if Telegram rejects as photo (size/format)
                        await message.answer_document(FSInputFile(p), reply_markup=kb.generated_footer_keyboard)
    except Exception as e:
        msg = str(e)
        if msg.startswith("INSUFFICIENT_BALANCE:image:"):
            _, _, price, balance = msg.split(":")
            await message.answer(txts.insufficient_balance.format(price=price, balance=balance), reply_markup=kb.insufficient_balance_keyboard)
        else:
            await message.answer(txts.generation_failed_image)
    finally:
        try:
            await waiting.delete()
        except Exception:
            pass
        # Не очищаем состояние — продолжаем итеративный диалог
        await state.set_state(cl.GenerationStates.waiting_image_prompt)

@generation_router.callback_query(F.data == "generate_video")
async def generate_video_callback_handler(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await callback.message.answer("Опишите видео, которое нужно сгенерировать")
    await state.set_state(cl.GenerationStates.waiting_video_prompt)

@generation_router.message(cl.GenerationStates.waiting_video_prompt)
async def handle_video_prompt(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if not message.text:
        await message.answer(txts.send_text_prompt)
        return
    prompt = message.text.strip()
    waiting = await message.answer(txts.waiting_generation)
    try:
        _, video_path = service.generate_video_dialog(user_id, prompt)
        if video_path:
            await message.answer_document(FSInputFile(video_path), reply_markup=kb.generated_footer_keyboard)
        else:
            await message.answer(txts.generation_no_result)
    except Exception as e:
        msg = str(e)
        if msg.startswith("INSUFFICIENT_BALANCE:video:"):
            _, _, price, balance = msg.split(":")
            await message.answer(txts.insufficient_balance.format(price=price, balance=balance), reply_markup=kb.insufficient_balance_keyboard)
        else:
            await message.answer(txts.generation_failed_video)
    finally:
        try:
            await waiting.delete()
        except Exception:
            pass
        # Не очищаем состояние — чтобы можно было уточнять промпт
        await state.set_state(cl.GenerationStates.waiting_video_prompt)

@generation_router.callback_query(F.data == "clear_dialog")
async def clear_dialog_callback_handler(callback: CallbackQuery):
    await callback.message.delete()
    service.clear_dialog(callback.from_user.id)
    await callback.message.answer("Диалог очищен.")