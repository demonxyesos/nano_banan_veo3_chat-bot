import sys
import types
import pytest

# Inject lightweight fakes for google SDK before importing service code
google_module = types.ModuleType("google")
genai_module = types.ModuleType("google.genai")
genai_types_module = types.ModuleType("google.genai.types")
genai_errors_module = types.ModuleType("google.genai.errors")

class _DummyClient:
    def __init__(self, api_key=None):
        self.api_key = api_key

google_module.genai = genai_module
sys.modules.setdefault("google", google_module)
sys.modules.setdefault("google.genai", genai_module)
sys.modules.setdefault("google.genai.types", genai_types_module)
sys.modules.setdefault("google.genai.errors", genai_errors_module)

# Provide Client symbol used by GenAIClient
setattr(genai_module, "Client", _DummyClient)

# Provide ServerError used in GenAIClient
class _DummyServerError(Exception):
    pass

setattr(genai_errors_module, "ServerError", _DummyServerError)

from app.services.generation_service import GenerationService
from app.utils.formatting import format_markdown


@pytest.mark.asyncio
async def test_dialog_saves_user_and_message(monkeypatch):
    service = GenerationService()

    # Bypass balance checks and charging for test determinism
    monkeypatch.setattr(service, "_precheck_balance", lambda *args, **kwargs: None)
    monkeypatch.setattr(service, "_charge", lambda *args, **kwargs: None)

    async def fake_gen(dialog, user_image=None):
        return (["Ответ как **маркдаун**"], [])

    monkeypatch.setattr(service.genai, "generate_image_with_context", fake_gen)

    texts, paths = await service.generate_image_dialog(telegram_id=123456, prompt="тест", user_image=None)
    assert texts and not paths
    assert "<b>маркдаун</b>" in format_markdown(texts[0])


