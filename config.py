import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Secrets and runtime configuration from environment
token = os.getenv('BOT_TOKEN', '')
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')

# ADMIN_IDS can be comma-separated integers: e.g. "123,456,789"
_admin_ids_str = os.getenv('ADMIN_IDS', '')
ADMIN_IDS = [int(x) for x in _admin_ids_str.split(',') if x.strip().isdigit()]

FLOAT_PRECISION_EPSILON = 1e-9  # Для сравнения float значений
MAX_DIALOG_HISTORY = 20  # Максимальное количество сообщений в истории диалога
VIDEO_POLLING_INTERVAL = 5  # Интервал проверки готовности видео (секунды)
MAX_RETRIES = 2  # Максимальное количество повторных попыток
BACKOFF_SECONDS = 2.0  # Базовая задержка между повторными попытками
DEFAULT_IMAGE_PRICE = 1.0  # Цена по умолчанию за изображение
DEFAULT_VIDEO_PRICE = 1.0  # Цена по умолчанию за видео
CURRENCY_USD = "USD"
TRANSACTION_DEBIT = "debit"
GENERATION_TYPE_IMAGE = "image"
GENERATION_TYPE_VIDEO = "video"
ROLE_ASSISTANT = "assistant"
ROLE_USER = "user"
IMAGE_EXT = "png"
VIDEO_EXT = "mp4"