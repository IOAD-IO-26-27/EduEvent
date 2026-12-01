from datetime import datetime, timedelta, timezone
import jwt
from accounts.schemas import TokenClaims, TokenPair


class InvalidTokenError(Exception):
    pass


class TokenService:

    def __init__(
        self,
        secret: str,
        accessLifetime: timedelta,
        refreshLifetime: timedelta,
        algorithm: str = "HS256",
    ):
        self._secret = secret
        self._accessLifetime = accessLifetime
        self._refreshLifetime = refreshLifetime
        self._algorithm = algorithm

    def issuePair(self, user) -> TokenPair:
        return TokenPair(
            accessToken=self._issue(user.id, "access", self._accessLifetime),
            refreshToken=self._issue(user.id, "refresh", self._refreshLifetime),
        )

    def decodeAccess(self, token: str) -> TokenClaims:
        return self._decode(token, "access")

    def decodeRefresh(self, token: str) -> TokenClaims:
        return self._decode(token, "refresh")

    def _issue(self, userId: int, tokenType: str, lifetime: timedelta) -> str:
        payload = {
            "sub": str(userId),
            "type": tokenType,
            "exp": datetime.now(timezone.utc) + lifetime,
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def _decode(self, token: str, tokenType: str) -> TokenClaims:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
        except jwt.PyJWTError:
            raise InvalidTokenError()

        # refreshToken nie może działać jako accessToken i odwrotnie
        if payload.get("type") != tokenType:
            raise InvalidTokenError()

        return TokenClaims(
            sub=int(payload["sub"]),
            exp=datetime.fromtimestamp(payload["exp"], timezone.utc),
            tokenType=tokenType,
        )
