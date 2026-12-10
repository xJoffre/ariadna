import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
DEMO_DIR = ROOT / "demo"

load_dotenv(ROOT / ".env")


def required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not set; define it in .env")
    return value


CHAT_MODEL = required("CHAT_MODEL")
EMBEDDING_MODEL = required("EMBEDDING_MODEL")
DATABASE_URL = required("DATABASE_URL")
GITHUB_CLIENT_ID = required("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = required("GITHUB_CLIENT_SECRET")
WEB_URL = required("WEB_URL")
GITHUB_APP_ID = required("GITHUB_APP_ID")
GITHUB_APP_SLUG = required("GITHUB_APP_SLUG")
GITHUB_WEBHOOK_SECRET = required("GITHUB_WEBHOOK_SECRET")
GITHUB_APP_PRIVATE_KEY = (ROOT / required("GITHUB_APP_PRIVATE_KEY_FILE")).read_text()
SECURE_COOKIES = WEB_URL.startswith("https://")
