from sqlalchemy.orm import Session
from database.models import User, Message, Generation, Settings, Transaction, AdminAction
import logging
from config import FLOAT_PRECISION_EPSILON

logger = logging.getLogger(__name__)

def get_user_by_telegram_id(session: Session, telegram_id: int) -> User | None:
    return session.query(User).filter(User.telegram_id == telegram_id).first()

def create_user(session: Session, telegram_id: int) -> User:
    user = User(telegram_id=telegram_id)
    session.add(user)
    session.commit()
    logger.info("User created: telegram_id=%s user_db_id=%s", telegram_id, user.id)
    return user

def update_user_balance(session: Session, user_id: int, amount: float):
    user = session.query(User).filter(User.id == user_id).first()
    if user:
        user.balance += amount
        session.commit()
        logger.info("User balance updated: user_db_id=%s amount=%s new_balance=%s", user_id, amount, user.balance)

def rules_accepted(session, telegram_id: int) -> bool:
    user = session.query(User).filter(User.telegram_id == telegram_id).first()
    return bool(user and user.rules_accepted == 1)

def accept_user_rules(session, telegram_id: int):
    user = session.query(User).filter(User.telegram_id == telegram_id).first()
    if user and user.rules_accepted == 0:
        user.rules_accepted = 1
        session.commit()
        logger.info("Rules accepted: telegram_id=%s user_db_id=%s", telegram_id, user.id)

def replenish_user_balance(session: Session, telegram_id: int, amount: float) -> float | None:
    if amount <= 0:
        return None

    user = session.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        return None

    user.balance = round(user.balance + amount, 2)
    session.commit()
    logger.info("Balance replenished: %s + %.2f → %.2f", telegram_id, amount, user.balance)
    return user.balance

# Dialog messages
def add_message(session: Session, user_id: int, role: str, content: str) -> Message:
    message = Message(user_id=user_id, role=role, content=content)
    session.add(message)
    session.commit()
    logger.debug("Message saved: user_db_id=%s role=%s id=%s", user_id, role, message.id)
    return message

def get_recent_messages(session: Session, user_id: int, limit: int = 20) -> list[Message]:
    return (
        session.query(Message)
        .filter(Message.user_id == user_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
        .all()
    )

def clear_user_messages(session: Session, user_id: int) -> int:
    deleted = session.query(Message).filter(Message.user_id == user_id).delete()
    session.commit()
    return deleted

# Generations
def create_generation(session: Session, user_id: int, gen_type: str, content_url: str) -> Generation:
    generation = Generation(user_id=user_id, type=gen_type, content_url=content_url)
    session.add(generation)
    session.commit()
    return generation

# Settings
def get_settings(session: Session) -> Settings:
    settings = session.query(Settings).first()
    if not settings:
        settings = Settings()
        session.add(settings)
        session.commit()
        logger.info("Default settings created: image_price=%s video_price=%s", settings.image_price_usd, settings.video_price_usd)
    return settings

def update_settings(session: Session, image_price_usd: float | None = None, video_price_usd: float | None = None) -> Settings:
    settings = get_settings(session)
    if image_price_usd is not None:
        settings.image_price_usd = image_price_usd
    if video_price_usd is not None:
        settings.video_price_usd = video_price_usd
    session.commit()
    logger.info("Settings updated: image_price=%s video_price=%s", settings.image_price_usd, settings.video_price_usd)
    return settings

# Transactions
def create_transaction(session: Session, user_id: int, amount: float, currency: str, tx_type: str, reference: str | None = None) -> Transaction:
    tx = Transaction(user_id=user_id, amount=amount, currency=currency, type=tx_type, reference=reference)
    session.add(tx)
    session.commit()
    logger.info("Transaction recorded: user_db_id=%s type=%s amount=%s ref=%s", user_id, tx_type, amount, reference)
    return tx

# Admin Audit
def add_admin_action(session: Session, admin_id: int, action: str, details: str | None = None) -> AdminAction:
    rec = AdminAction(admin_id=admin_id, action=action, details=details)
    session.add(rec)
    session.commit()
    logger.info("Admin action: admin_id=%s action=%s details=%s", admin_id, action, details)
    return rec

def debit_user_balance(session: Session, telegram_id: int, amount: float) -> float | None:
    if amount <= 0:
        raise ValueError("Сумма списания должна быть положительной")

    user = session.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        return None

    if user.balance < amount - FLOAT_PRECISION_EPSILON:  # защита от float-ошибок
        return None  # недостаточно средств

    user.balance = round(user.balance - amount, 2)
    session.commit()
    logger.info("Balance debited: %s - %.2f → %.2f", telegram_id, amount, user.balance)
    return user.balance