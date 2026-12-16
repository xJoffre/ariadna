import os
import tempfile

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
with tempfile.NamedTemporaryFile("wb", suffix=".pem", delete=False) as key_file:
    key_file.write(
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )

os.environ.update(
    CHAT_MODEL="test",
    EMBEDDING_MODEL="test",
    RERANK_MODEL="test",
    JUDGE_MODEL="test",
    DATABASE_URL="postgresql://test",
    GITHUB_CLIENT_ID="test",
    GITHUB_CLIENT_SECRET="test",
    WEB_URL="http://localhost:3000",
    GITHUB_APP_ID="1",
    GITHUB_WEBHOOK_SECRET="webhook-secret",
    GITHUB_APP_SLUG="ariadna-test",
    GITHUB_APP_PRIVATE_KEY_FILE=key_file.name,
    GOOGLE_CLIENT_ID="test",
    GOOGLE_CLIENT_SECRET="test",
    GOOGLE_REDIRECT_URI="http://localhost:8000/connections/google/callback",
    GOOGLE_WEBHOOK_URL="https://hooks.example/webhooks/google",
    CREDENTIALS_KEY=Fernet.generate_key().decode(),
    SLACK_CLIENT_ID="test",
    SLACK_CLIENT_SECRET="test",
    SLACK_REDIRECT_URI="http://localhost:8000/connections/slack/callback",
    MCP_URL="http://localhost:8001/mcp",
)
