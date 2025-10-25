from database.uow import UnitOfWork

# Proxy to the single, app-wide engine and session factory owned by UnitOfWork
engine = UnitOfWork.get_engine()
SessionLocal = UnitOfWork.get_session_factory()