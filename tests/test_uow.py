from database.uow import UnitOfWork


def test_uow_creates_user_and_commits():
    telegram_id = 987654321

    with UnitOfWork() as uow:
        existing = uow.users.get_by_telegram_id(telegram_id)
        if existing:
            # ensure clean slate for this user id
            uow.session.delete(existing)
            uow.commit()

    with UnitOfWork() as uow:
        user = uow.users.create(telegram_id)
        # Ensure INSERT executed so id is populated
        uow.session.flush()
        assert user.id is not None

    with UnitOfWork() as uow:
        same = uow.users.get_by_telegram_id(telegram_id)
        assert same is not None


