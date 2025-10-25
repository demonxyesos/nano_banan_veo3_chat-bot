from typing import Optional, List
from sqlalchemy.orm import Session
from database.models import User, Message, Generation, Settings, Transaction, AdminAction


class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        return self.session.query(User).filter(User.telegram_id == telegram_id).first()

    def create(self, telegram_id: int) -> User:
        user = User(telegram_id=telegram_id)
        self.session.add(user)
        return user


class MessageRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, user_id: int, role: str, content: str) -> Message:
        m = Message(user_id=user_id, role=role, content=content)
        self.session.add(m)
        return m

    def get_recent(self, user_id: int, limit: int = 20) -> List[Message]:
        return (
            self.session.query(Message)
            .filter(Message.user_id == user_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )

    def clear_for_user(self, user_id: int) -> int:
        deleted = self.session.query(Message).filter(Message.user_id == user_id).delete()
        return deleted


class GenerationRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, user_id: int, gen_type: str, content_url: str) -> Generation:
        g = Generation(user_id=user_id, type=gen_type, content_url=content_url)
        self.session.add(g)
        return g


class SettingsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_or_create(self) -> Settings:
        s = self.session.query(Settings).first()
        if not s:
            s = Settings()
            self.session.add(s)
        return s

    def update(self, image_price_usd: float | None = None, video_price_usd: float | None = None) -> Settings:
        s = self.get_or_create()
        if image_price_usd is not None:
            s.image_price_usd = image_price_usd
        if video_price_usd is not None:
            s.video_price_usd = video_price_usd
        return s


class TransactionRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, user_id: int, amount: int, currency: str, tx_type: str, reference: str | None = None) -> Transaction:
        t = Transaction(user_id=user_id, amount=amount, currency=currency, type=tx_type, reference=reference)
        self.session.add(t)
        return t


class AdminActionRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, admin_id: int, action: str, details: str | None = None) -> AdminAction:
        rec = AdminAction(admin_id=admin_id, action=action, details=details)
        self.session.add(rec)
        return rec


