from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
import app.keyboards as kb
import app.classes as cl
from app.profile_service import get_profile_text, process_replenish_amount

profile_router = Router()

@profile_router.callback_query(F.data == "profile")
async def profile_callback_handler(callback: CallbackQuery):
    telegram_id = callback.from_user.id
    text, reply_markup = get_profile_text(telegram_id)
    await callback.message.delete()
    await callback.message.answer(text, reply_markup=reply_markup, parse_mode='HTML')

@profile_router.callback_query(F.data == "replenish_balance")
async def replenish_balance_callback_handler(callback: CallbackQuery, state: FSMContext):
    await callback.message.delete()
    await callback.message.answer("Введите сумму для пополнения баланса:")
    await state.set_state(cl.Profile_payment.waiting_for_amount)

@profile_router.message(cl.Profile_payment.waiting_for_amount)
async def process_amount(message: Message, state: FSMContext):
    text, reply_markup = process_replenish_amount(message.from_user.id, message.text)
    await message.answer(text, reply_markup=reply_markup)
    await state.clear()