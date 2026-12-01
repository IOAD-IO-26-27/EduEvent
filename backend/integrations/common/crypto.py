from cryptography.fernet import Fernet

from integrations import config


def encrypt(text: str) -> str:
    fernet = Fernet(config.TOKEN_ENCRYPTION_KEY)
    encryptedBytes = fernet.encrypt(text.encode())
    return encryptedBytes.decode()


def decrypt(encryptedText: str) -> str:
    fernet = Fernet(config.TOKEN_ENCRYPTION_KEY)
    decryptedBytes = fernet.decrypt(encryptedText.encode())
    return decryptedBytes.decode()
