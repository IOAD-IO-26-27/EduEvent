import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from integrations import config
from integrations.common.db import utcNow
from integrations.common.errors import IntegrationError
from integrations.common.models import Provider
from integrations.dependencies import oauthRepository, oauthTokenManager
from integrations.oauth.current_user import getCurrentUserId
from integrations.oauth.models import OAuthState
from integrations.oauth.providers import PROVIDERS, getRedirectUri

logger = logging.getLogger(__name__)

router = APIRouter(tags=["integrations"])


@router.get("/integrations/oauth/{provider}/connect")
def connect(provider: Provider, userId: int = Depends(getCurrentUserId)):
    providerConfig = PROVIDERS[provider.value]
    if providerConfig["client_id"] == "":
        raise HTTPException(
            status_code=500, detail=f"{provider.value} is not configured"
        )

    state = secrets.token_urlsafe(32)
    oauthRepository.saveState(
        OAuthState(
            state=state,
            userId=userId,
            provider=provider.value,
            expiresAt=utcNow() + timedelta(minutes=10),
        )
    )

    params = {
        "client_id": providerConfig["client_id"],
        "redirect_uri": getRedirectUri(provider.value),
        "response_type": "code",
        "scope": providerConfig["scopes"],
        "state": state,
    }
    if provider == Provider.google:
        params["access_type"] = "offline"
        params["prompt"] = "consent"

    authorizationUrl = providerConfig["authorize_url"] + "?" + urlencode(params)
    return {"authorizationUrl": authorizationUrl}


@router.get("/integrations/oauth/{provider}/callback")
def callback(
    provider: Provider, code: str = None, state: str = None, error: str = None
):
    if state is None:
        return redirectToFrontend(provider.value, "missing_state")

    savedState = oauthRepository.findState(state)
    oauthRepository.deleteState(state)

    if (
        savedState is None
        or savedState.isExpired()
        or savedState.provider != provider.value
    ):
        return redirectToFrontend(provider.value, "invalid_state")

    if error is not None:
        return redirectToFrontend(provider.value, error)

    if code is None:
        return redirectToFrontend(provider.value, "missing_code")

    try:
        oauthTokenManager.exchangeCodeForTokens(provider.value, code, savedState.userId)
    except IntegrationError as exchangeError:
        logger.warning(
            f"OAuth callback failed for user {savedState.userId} ({provider.value}): {exchangeError}"
        )
        return redirectToFrontend(provider.value, "token_exchange_failed")

    return redirectToFrontend(provider.value, None)


def redirectToFrontend(provider: str, error: str | None) -> RedirectResponse:
    url = f"{config.FRONTEND_BASE_URL}/integrations/oauth/{provider}/callback"
    if error is not None:
        url = url + "?" + urlencode({"error": error})
    return RedirectResponse(url)
