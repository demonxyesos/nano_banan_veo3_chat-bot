import asyncio
import logging
import os
from logging.handlers import RotatingFileHandler
import bot as class_bot
from database.migrations.init_db import init_db

async def main():
    chatbot = class_bot.ChatBot()
    await chatbot.start()
    
if __name__ == '__main__':
    init_db()
    os.makedirs('logs', exist_ok=True)
    log_formatter = logging.Formatter('[%(asctime)s] %(levelname)s %(name)s: %(message)s')
    file_handler = RotatingFileHandler('logs/bot.log', maxBytes=5_000_000, backupCount=3, encoding='utf-8')
    file_handler.setFormatter(log_formatter)
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(log_formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(stream_handler)
    asyncio.run(main())