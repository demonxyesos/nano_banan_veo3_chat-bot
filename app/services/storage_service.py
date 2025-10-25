import os
import uuid
from typing import Tuple


class StorageService:
    def __init__(self, base_dir: str = "storage"):
        # make base_dir absolute under project root
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.base_dir = os.path.join(root, base_dir)
        os.makedirs(self.base_dir, exist_ok=True)

    def _user_dir(self, telegram_id: int) -> str:
        path = os.path.join(self.base_dir, str(telegram_id))
        os.makedirs(path, exist_ok=True)
        return path

    def save_user_image(self, telegram_id: int, image_bytes: bytes, ext: str = "png") -> str:
        user_dir = self._user_dir(telegram_id)
        filename = f"{uuid.uuid4().hex}.{ext}"
        path = os.path.join(user_dir, filename)
        with open(path, "wb") as f:
            f.write(image_bytes)
        return path

    def save_user_video(self, telegram_id: int, video_bytes: bytes, ext: str = "mp4") -> str:
        user_dir = self._user_dir(telegram_id)
        filename = f"{uuid.uuid4().hex}.{ext}"
        path = os.path.join(user_dir, filename)
        with open(path, "wb") as f:
            f.write(video_bytes)
        return path

    def cleanup_user(self, telegram_id: int):
        # optionally implement TTL/size quota cleanup
        pass


