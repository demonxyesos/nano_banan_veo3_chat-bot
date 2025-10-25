from database.db import SessionLocal
from database.queries import replenish_user_balance, get_user_by_telegram_id
import app.keyboards as kb
from context.text import (
    profile_text_template, user_not_found_text, positive_amount_text, correct_amount_text, balance_success_text
)

def get_profile_text(telegram_id: int):
    session = SessionLocal()
    user = get_user_by_telegram_id(session, telegram_id)
    session.close()
    if user:
        profile_text = profile_text_template.format(
            telegram_id=user.telegram_id,
            balance=user.balance,
            rules_accepted='Приняты' if user.rules_accepted else 'Не приняты',
            created_at=user.created_at.strftime('%d.%m.%Y %H:%M')
        )
        return profile_text, kb.profile_keyboard
    else:
        return user_not_found_text, None

def process_replenish_amount(telegram_id: int, amount_text: str):
    try:
        amount = float(amount_text.strip())
        if amount <= 0:
            return positive_amount_text, kb.back_menu_keyboard
    except ValueError:
        return correct_amount_text, kb.back_menu_keyboard

    session = SessionLocal()
    new_balance = replenish_user_balance(session, telegram_id, amount)
    session.close()

    if new_balance is not None:
        return balance_success_text.format(amount=amount, new_balance=new_balance), kb.back_menu_keyboard
    else:
        return user_not_found_text, kb.back_menu_keyboard