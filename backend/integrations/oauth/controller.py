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
from integrations.dependencies import oauth_repository, oauth_token_manager
from integrations.oauth.current_user import getCurrentUserId
from integrations.oauth.models import OAuthState
from integrations.oauth.providers import PROVIDERS, getRedirectUri

logger = logging.getLogger(__name__)

router = APIRouter(tags=["integrations"])


@router.get("/integrations/oauth/{provider}/connect")
def connect(provider: Provider, user_id: int = Depends(getCurrentUserId)):
    provider_config = PROVIDERS[provider.value]
    if provider_config["client_id"] == "":
        raise HTTPException(
            status_code=500, detail=f"{provider.value} is not configured"
        )

    state = secrets.token_urlsafe(32)
    oauth_repository.saveState(
        OAuthState(
            state=state,
            user_id=user_id,
            provider=provider.value,
            expires_at=utcNow() + timedelta(minutes=10),
        )
    )

    params = {
        "client_id": provider_config["client_id"],
        "redirect_uri": getRedirectUri(provider.value),
        "response_type": "code",
        "scope": provider_config["scopes"],
        "state": state,
    }
    if provider == Provider.google:
        params["access_type"] = "offline"
        params["prompt"] = "consent"

    authorization_url = provider_config["authorize_url"] + "?" + urlencode(params)
    return {"authorizationUrl": authorization_url}


@router.get("/integrations/oauth/{provider}/callback")
def callback(
    provider: Provider, code: str = None, state: str = None, error: str = None
):
    if state is None:
        return redirectToFrontend(provider.value, "missing_state")

    saved_state = oauth_repository.findState(state)
    oauth_repository.deleteState(state)

    if (
        saved_state is None
        or saved_state.isExpired()
        or saved_state.provider != provider.value
    ):
        return redirectToFrontend(provider.value, "invalid_state")

    if error is not None:
        return redirectToFrontend(provider.value, error)

    if code is None:
        return redirectToFrontend(provider.value, "missing_code")

    try:
        oauth_token_manager.exchangeCodeForTokens(
            provider.value, code, saved_state.user_id
        )
    except IntegrationError as exchange_error:
        logger.warning(
            f"OAuth callback failed for user {saved_state.user_id} ({provider.value}): {exchange_error}"
        )
        return redirectToFrontend(provider.value, "token_exchange_failed")

    return redirectToFrontend(provider.value, None)


def redirectToFrontend(provider: str, error: str | None) -> RedirectResponse:
    url = f"{config.FRONTEND_BASE_URL}/integrations/oauth/{provider}/callback"
    if error is not None:
        url = url + "?" + urlencode({"error": error})
    return RedirectResponse(url)
