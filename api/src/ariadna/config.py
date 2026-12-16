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
RERANK_MODEL = required("RERANK_MODEL")
JUDGE_MODEL = required("JUDGE_MODEL")
DATABASE_URL = required("DATABASE_URL")
GITHUB_CLIENT_ID = required("GITHUB_CLIENT_ID")
GITHUB_CLIENT_SECRET = required("GITHUB_CLIENT_SECRET")
WEB_URL = required("WEB_URL")
GITHUB_APP_ID = required("GITHUB_APP_ID")
GITHUB_APP_SLUG = required("GITHUB_APP_SLUG")
GITHUB_WEBHOOK_SECRET = required("GITHUB_WEBHOOK_SECRET")
GOOGLE_CLIENT_ID = required("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = required("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = required("GOOGLE_REDIRECT_URI")
GOOGLE_WEBHOOK_URL = required("GOOGLE_WEBHOOK_URL")
CREDENTIALS_KEY = required("CREDENTIALS_KEY")
SLACK_CLIENT_ID = required("SLACK_CLIENT_ID")
SLACK_CLIENT_SECRET = required("SLACK_CLIENT_SECRET")
SLACK_REDIRECT_URI = required("SLACK_REDIRECT_URI")
MCP_URL = required("MCP_URL")
OTEL_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
DEMO_PERSONAS = [
    tuple(item.strip().rsplit("=", 1))
    for item in os.environ.get("DEMO_PERSONAS", "").split(";")
    if item.strip()
]
DEMO_MODE = bool(DEMO_PERSONAS)
GITHUB_APP_PRIVATE_KEY = (ROOT / required("GITHUB_APP_PRIVATE_KEY_FILE")).read_text()
SECURE_COOKIES = WEB_URL.startswith("https://")
