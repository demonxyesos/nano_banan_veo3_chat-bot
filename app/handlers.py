from aiogram import Router, F
from aiogram.types import Message,CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
import context.text as txt
import app.keyboards as kb
import app.classes as cl
from app.services.generation_service import GenerationService

from database.db import SessionLocal
import database.queries as querys
from config import ADMIN_IDS
import context.text as txts

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    session = SessionLocal()
    try:
        telegram_id = message.from_user.id
        user = querys.get_user_by_telegram_id(session, telegram_id)
        if not user:
            user = querys.create_user(session, telegram_id)
            await message.answer(txt.rules_text, reply_markup=kb.rules_keyboard)
        elif user.rules_accepted == 0:
            await message.answer(txt.rules_text, reply_markup=kb.rules_keyboard)
        else:
            await message.answer(txt.menu_text, reply_markup=kb.menu_keyboard, parse_mode='HTML')
    finally:
        session.close()
    
@router.callback_query(F.data == "accept_rules")
async def accept_rules_callback_handler(callback: CallbackQuery):
    session = SessionLocal()
    try:
        telegram_id = callback.from_user.id
        querys.accept_user_rules(session, telegram_id)
    finally:
        session.close()
    await callback.message.delete()
    await callback.message.answer(txt.menu_text, reply_markup=kb.menu_keyboard, parse_mode='HTML')

@router.callback_query(F.data == "back_menu")
async def back_menu_handler(callback: CallbackQuery):
    await callback.message.delete()
    await callback.message.answer(txt.menu_text, reply_markup=kb.menu_keyboard, parse_mode='HTML')

@router.callback_query(F.data == "clear_and_menu")
async def clear_and_menu_handler(callback: CallbackQuery):
    service = GenerationService()
    service.clear_dialog(callback.from_user.id)
    await callback.answer()
    try:
        await callback.message.edit_text(txt.menu_text, reply_markup=kb.menu_keyboard, parse_mode='HTML')
    except Exception:
        await callback.message.answer(txt.menu_text, reply_markup=kb.menu_keyboard, parse_mode='HTML')

def _is_admin(user_id: int) -> bool:
    return user_id in set(ADMIN_IDS)

@router.message(Command("admin"))
async def admin_entry(message: Message):
    if not _is_admin(message.from_user.id):
        return
    await message.answer(txts.admin_panel_title, reply_markup=kb.admin_keyboard)

from app.admin_handlers import admin_router  # re-export if needed