import base64
import hashlib
import hmac
import bcrypt


class PasswordHasher:

    def __init__(self, pepper: str):
        self._pepper = pepper.encode()

    def _addPepper(self, plain: str) -> bytes:
        digest = hmac.new(self._pepper, plain.encode(), hashlib.sha256).digest()
        return base64.b64encode(digest)

    def hash(self, plain: str) -> str:
        return bcrypt.hashpw(self._addPepper(plain), bcrypt.gensalt()).decode()

    def verify(self, plain: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(self._addPepper(plain), hashed.encode())
        except ValueError:
            return False
