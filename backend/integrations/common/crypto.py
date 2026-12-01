from cryptography.fernet import Fernet

from integrations import config


def encrypt(value: str) -> str:
    return Fernet(config.TOKEN_ENCRYPTION_KEY).encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    return Fernet(config.TOKEN_ENCRYPTION_KEY).decrypt(value.encode()).decode()
