from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.db import SessionLocal
import database.queries as querys
from config import ADMIN_IDS
import context.text as txts
import app.classes as cl
from app.utils.formatting import format_markdown

admin_router = Router()

def _is_admin(user_id: int) -> bool:
    return user_id in set(ADMIN_IDS)

@admin_router.callback_query(F.data == "admin_show_prices")
async def admin_show_prices(callback: CallbackQuery):
    if not _is_admin(callback.from_user.id):
        return
    session = SessionLocal()
    try:
        s = querys.get_settings(session)
        await callback.message.answer(txts.current_prices.format(img=s.image_price_usd, vid=s.video_price_usd))
    finally:
        session.close()

@admin_router.callback_query(F.data == "admin_set_img_price")
async def admin_set_img_price(callback: CallbackQuery, state: FSMContext):
    if not _is_admin(callback.from_user.id):
        return
    await callback.message.answer(txts.enter_new_img_price)
    await state.set_state(cl.AdminStates.waiting_new_image_price)

@admin_router.message(cl.AdminStates.waiting_new_image_price)
async def admin_save_img_price(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id):
        return
    try:
        value = float(message.text.replace(',', '.'))
    except Exception:
        value = -1
    if value <= 0:
        await message.answer(txts.must_be_positive_number)
        return
    session = SessionLocal()
    try:
        s = querys.update_settings(session, image_price_usd=round(value, 2))
        querys.add_admin_action(session, message.from_user.id, "update_image_price", details=str(s.image_price_usd))
        await message.answer(f"Цена за изображение обновлена: ${s.image_price_usd:.2f}")
    finally:
        session.close()
    await state.clear()

@admin_router.callback_query(F.data == "admin_set_vid_price")
async def admin_set_vid_price(callback: CallbackQuery, state: FSMContext):
    if not _is_admin(callback.from_user.id):
        return
    await callback.message.answer(txts.enter_new_vid_price)
    await state.set_state(cl.AdminStates.waiting_new_video_price)

@admin_router.message(cl.AdminStates.waiting_new_video_price)
async def admin_save_vid_price(message: Message, state: FSMContext):
    if not _is_admin(message.from_user.id):
        return
    try:
        value = float(message.text.replace(',', '.'))
    except Exception:
        value = -1
    if value <= 0:
        await message.answer(txts.must_be_positive_number)
        return
    session = SessionLocal()
    try:
        s = querys.update_settings(session, video_price_usd=round(value, 2))
        querys.add_admin_action(session, message.from_user.id, "update_video_price", details=str(s.video_price_usd))
        await message.answer(f"Цена за видео обновлена: ${s.video_price_usd:.2f}")
    finally:
        session.close()
    await state.clear()



@admin_router.message(F.text.startswith("/"))
async def admin_test_format(message: Message):
    if not _is_admin(message.from_user.id):
        return
    sample = (
        "Привет! Я Gemini. Ниже — быстрый демо-пример форматирования.\n\n"
        "*Маркерные пункты:*\n"
        "- _Курсив_ внутри списка\n"
        "- **Жирный акцент**\n\n"
        "Инлайн-код: `pip install aiogram`\n\n"
        "Блок кода:\n"
        "```python\n"
        "def greet(name: str) -> str:\n"
        "    return f'Hello, {name}!'\n"
        "print(greet('Gemini'))\n"
        "```\n\n"
        "Спасибо за внимание — продолжайте тест!"
    )
    formatted = format_markdown(sample)
    await message.answer(formatted, parse_mode='HTML')

