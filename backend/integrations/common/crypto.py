from cryptography.fernet import Fernet

from integrations import config


def encrypt(text: str) -> str:
    fernet = Fernet(config.TOKEN_ENCRYPTION_KEY)
    encrypted_bytes = fernet.encrypt(text.encode())
    return encrypted_bytes.decode()


def decrypt(encrypted_text: str) -> str:
    fernet = Fernet(config.TOKEN_ENCRYPTION_KEY)
    decrypted_bytes = fernet.decrypt(encrypted_text.encode())
    return decrypted_bytes.decode()
