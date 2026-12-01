import logging
from datetime import timedelta

import httpx

from integrations import config
from integrations.common import crypto
from integrations.common.db import utcNow
from integrations.common.errors import PermanentError, TransientError
from integrations.oauth.models import OAuthToken
from integrations.oauth.providers import PROVIDERS, getRedirectUri
from integrations.oauth.repository import OAuthTokenRepository

logger = logging.getLogger(__name__)


class OAuthTokenManager:
    def __init__(self, repository: OAuthTokenRepository):
        self.repository = repository

    def exchangeCodeForTokens(self, provider: str, code: str, userId: int) -> None:
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": getRedirectUri(provider),
            "client_id": PROVIDERS[provider]["client_id"],
            "client_secret": PROVIDERS[provider]["client_secret"],
        }
        responseJson = self.callTokenEndpoint(provider, data)
        self.saveTokens(provider, userId, responseJson)

    def isConnected(self, provider: str, userId: int) -> bool:
        token = self.repository.findByUserAndProvider(userId, provider)
        return token is not None

    def getAccessToken(self, provider: str, userId: int) -> str | None:
        token = self.repository.findByUserAndProvider(userId, provider)
        if token is None:
            return None

        if not token.isExpired():
            return crypto.decrypt(token.accessToken)

        return self.refreshAccessToken(provider, userId)

    def refreshAccessToken(self, provider: str, userId: int) -> str | None:
        token = self.repository.findByUserAndProvider(userId, provider)
        if token is None or token.refreshToken is None:
            return None

        data = {
            "grant_type": "refresh_token",
            "refresh_token": crypto.decrypt(token.refreshToken),
            "client_id": PROVIDERS[provider]["client_id"],
            "client_secret": PROVIDERS[provider]["client_secret"],
        }
        if provider == "microsoft":
            data["scope"] = PROVIDERS[provider]["scopes"]

        try:
            responseJson = self.callTokenEndpoint(provider, data)
        except PermanentError as error:
            logger.warning(
                f"Refresh token rejected for user {userId} ({provider}): {error}"
            )
            return None

        self.saveTokens(provider, userId, responseJson)
        return responseJson["access_token"]

    def callTokenEndpoint(self, provider: str, data: dict) -> dict:
        try:
            response = httpx.post(
                PROVIDERS[provider]["token_url"],
                data=data,
                timeout=config.HTTP_TIMEOUT_SECONDS,
            )
        except httpx.HTTPError as error:
            raise TransientError(f"Cannot connect to {provider}: {error}")

        if response.status_code == 429 or response.status_code >= 500:
            raise TransientError(
                f"{provider} token endpoint returned {response.status_code}"
            )

        if response.status_code != 200:
            raise PermanentError(
                f"{provider} token endpoint returned {response.status_code}: {response.text}"
            )

        return response.json()

    def saveTokens(self, provider: str, userId: int, responseJson: dict) -> None:
        token = self.repository.findByUserAndProvider(userId, provider)
        if token is None:
            token = OAuthToken(userId=userId, provider=provider)

        token.accessToken = crypto.encrypt(responseJson["access_token"])
        token.expiresAt = utcNow() + timedelta(seconds=responseJson["expires_in"])

        if "refresh_token" in responseJson:
            token.refreshToken = crypto.encrypt(responseJson["refresh_token"])

        self.repository.saveToken(token)
