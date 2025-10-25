from aiogram import Bot, Dispatcher
from config import token
from app.profile_handlers import profile_router
from app.generation_handlers import generation_router
from app.information_handlers import information_router
from app.handlers import router
from app.admin_handlers import admin_router

class ChatBot:
    def __init__(self):
        self.bot = Bot(token=token)
        self.dp = Dispatcher()

    async def start(self):
        self.dp.include_router(router)
        self.dp.include_router(generation_router)
        self.dp.include_router(profile_router)
        self.dp.include_router(information_router)
        self.dp.include_router(admin_router)
        await self.dp.start_polling(self.bot)

# Removed legacy placeholder services to avoid confusion with real services