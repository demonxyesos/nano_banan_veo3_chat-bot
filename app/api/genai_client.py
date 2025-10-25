from typing import List, Optional, Tuple, Union
from google import genai
from google.genai import types as genai_types
from google.genai.errors import ServerError
from PIL import Image
from io import BytesIO
import asyncio
import logging
from config import GOOGLE_API_KEY, MAX_RETRIES, BACKOFF_SECONDS, VIDEO_POLLING_INTERVAL


class GenAIClient:
    def __init__(self, api_key: Optional[str] = None, max_retries: int = MAX_RETRIES, backoff_seconds: float = BACKOFF_SECONDS):
        key = api_key or GOOGLE_API_KEY or None
        self.client = genai.Client(api_key=key)
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.logger = logging.getLogger(self.__class__.__name__)


    async def generate_image_with_context(self, contents: List[str], user_image: Optional[Image.Image] = None) -> Tuple[List[str], List[bytes]]:
        """Returns (texts, images_bytes). Supports both text-only and image editing."""
        attempt = 0
        last_err: Exception | None = None
        while attempt <= self.max_retries:
            try:
                loop = asyncio.get_event_loop()
                
                # Подготавливаем содержимое для API
                if user_image:
                    # Редактирование изображения: текст + изображение
                    api_contents = ["\n".join(contents), user_image]
                else:
                    # Обычная генерация: только текст
                    api_contents = ["\n".join(contents)]
                
                response = await loop.run_in_executor(
                    None,
                    lambda: self.client.models.generate_content(
                        model="gemini-2.5-flash-image-preview",
                        contents=api_contents,
                    )
                )
                print(response)
                texts: List[str] = []
                images: List[bytes] = []
                candidate0 = response.candidates[0] if response.candidates else None
                parts = candidate0.content.parts if candidate0 and candidate0.content else []
                for part in parts:
                    if getattr(part, "text", None):
                        texts.append(part.text)
                    elif getattr(part, "inline_data", None):
                        images.append(part.inline_data.data)
                return texts, images
            except ServerError as e:
                last_err = e
                attempt += 1
                self.logger.warning("Image gen retry %s/%s due to server error: %s", attempt, self.max_retries, str(e))
                if attempt > self.max_retries:
                    break
                await asyncio.sleep(self.backoff_seconds * attempt)
            except Exception as e:
                last_err = e
                break
        assert last_err is not None
        raise last_err

    async def generate_video_with_context(
        self,
        contents: List[str],
        aspect_ratio: Optional[str] = None,
        resolution: Optional[str] = None,
        negative_prompt: Optional[str] = None,
        person_generation: Optional[str] = None,
    ) -> bytes:
        """Generates a video using Imagen + Veo pipeline and returns MP4 bytes."""
        prompt = "\n".join(contents)
        attempt = 0
        last_err: Exception | None = None
        while attempt <= self.max_retries:
            try:
                loop = asyncio.get_event_loop()
                
                # Генерируем изображение
                imagen = await loop.run_in_executor(
                    None,
                    lambda: self.client.models.generate_images(
                        model="imagen-4.0-generate-001",
                        prompt=prompt,
                    )
                )

                # Defensive checks: ensure at least one generated image is available
                generated_images = getattr(imagen, "generated_images", None)
                if not generated_images or len(generated_images) == 0 or getattr(generated_images[0], "image", None) is None:
                    raise ValueError("Upstream image generation returned no images for video pipeline")

                # Генерируем видео
                operation = await loop.run_in_executor(
                    None,
                    lambda: self.client.models.generate_videos(
                        model="veo-3.0-generate-001",
                        prompt=prompt,
                        image=generated_images[0].image,
                    )
                )

                # Ожидаем завершения генерации видео
                while not operation.done:
                    await asyncio.sleep(VIDEO_POLLING_INTERVAL)
                    operation = await loop.run_in_executor(
                        None,
                        lambda: self.client.operations.get(operation)
                    )

                video = operation.response.generated_videos[0]
                downloaded = await loop.run_in_executor(
                    None,
                    lambda: self.client.files.download(file=video.video)
                )
                # The SDK may return raw bytes or a file-like object depending on version
                if isinstance(downloaded, (bytes, bytearray)):
                    return bytes(downloaded)
                if hasattr(downloaded, "read"):
                    return downloaded.read()
                # Fallback: try to access `.data` if present
                data = getattr(downloaded, "data", None)
                if isinstance(data, (bytes, bytearray)):
                    return bytes(data)
                raise TypeError("Unexpected download type from GenAI client")
            except ServerError as e:
                last_err = e
                attempt += 1
                self.logger.warning("Video gen retry %s/%s due to server error: %s", attempt, self.max_retries, str(e))
                if attempt > self.max_retries:
                    break
                await asyncio.sleep(self.backoff_seconds * attempt)
            except Exception as e:
                last_err = e
                break
        assert last_err is not None
        raise last_err


