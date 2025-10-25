from contextlib import AbstractContextManager
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine
import os
from database.repositories import (
    UserRepository,
    MessageRepository,
    GenerationRepository,
    SettingsRepository,
    TransactionRepository,
    AdminActionRepository,
)


class UnitOfWork(AbstractContextManager):
    _engine = None
    _SessionLocal: sessionmaker | None = None

    @classmethod
    def _ensure_pool_initialized(cls):
        if cls._engine is None or cls._SessionLocal is None:
            # Build absolute path to DB in project root to avoid recreating DB from different CWDs
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(project_root, "chatbot.db")
            database_url = f"sqlite:///{db_path}"
            # echo can be toggled via env later if needed
            cls._engine = create_engine(database_url, echo=True)
            cls._SessionLocal = sessionmaker(bind=cls._engine)

    @classmethod
    def get_engine(cls):
        cls._ensure_pool_initialized()
        return cls._engine

    @classmethod
    def get_session_factory(cls) -> sessionmaker:
        cls._ensure_pool_initialized()
        return cls._SessionLocal  # type: ignore[return-value]
    def __init__(self):
        self.session: Session | None = None
        self.users: UserRepository | None = None
        self.messages: MessageRepository | None = None
        self.generations: GenerationRepository | None = None
        self.settings: SettingsRepository | None = None
        self.transactions: TransactionRepository | None = None
        self.admin_actions: AdminActionRepository | None = None

    def __enter__(self):
        SessionLocal = self.get_session_factory()
        self.session = SessionLocal()
        self.users = UserRepository(self.session)
        self.messages = MessageRepository(self.session)
        self.generations = GenerationRepository(self.session)
        self.settings = SettingsRepository(self.session)
        self.transactions = TransactionRepository(self.session)
        self.admin_actions = AdminActionRepository(self.session)
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.session.commit()
            else:
                self.session.rollback()
        finally:
            self.session.close()

    def commit(self):
        if self.session is not None:
            self.session.commit()


