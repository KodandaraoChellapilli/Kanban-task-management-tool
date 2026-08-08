from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
SESSION_COOKIE_NAME = "pm_session"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "openai/gpt-oss-120b"
