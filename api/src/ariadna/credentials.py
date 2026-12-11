from cryptography.fernet import Fernet

from ariadna.config import CREDENTIALS_KEY

BOX = Fernet(CREDENTIALS_KEY)


def seal(secret: str) -> bytes:
    return BOX.encrypt(secret.encode())


def unseal(sealed: bytes) -> str:
    return BOX.decrypt(sealed).decode()
