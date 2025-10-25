from aiogram import Router, F
from aiogram.types import CallbackQuery
import app.keyboards as kb
from app.information_service import get_info_text

information_router = Router()

@information_router.callback_query(F.data == "information")
async def information_callback_handler(callback: CallbackQuery):
    await callback.message.delete()
    info_text = get_info_text()
    await callback.message.answer(info_text, reply_markup=kb.back_menu_keyboard, parse_mode='HTML')


