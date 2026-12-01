import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from integrations import config
from integrations.common.db import utc_now
from integrations.common.errors import IntegrationError
from integrations.common.models import Provider
from integrations.dependencies import oauth_repository, oauth_token_manager
from integrations.oauth.current_user import get_current_user_id
from integrations.oauth.models import OAuthState
from integrations.oauth.providers import PROVIDERS, get_redirect_uri

logger = logging.getLogger(__name__)

router = APIRouter(tags=["integrations"])


@router.get("/integrations/oauth/{provider}/connect")
def connect(provider: Provider, user_id: int = Depends(get_current_user_id)):
    provider_config = PROVIDERS[provider.value]
    if provider_config["client_id"] == "":
        raise HTTPException(
            status_code=500, detail=f"{provider.value} is not configured"
        )

    state = secrets.token_urlsafe(32)
    oauth_repository.save_state(
        OAuthState(
            state=state,
            user_id=user_id,
            provider=provider.value,
            expires_at=utc_now() + timedelta(minutes=10),
        )
    )

    params = {
        "client_id": provider_config["client_id"],
        "redirect_uri": get_redirect_uri(provider.value),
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
        return redirect_to_frontend(provider.value, "error", "missing_state")

    saved_state = oauth_repository.find_state(state)
    oauth_repository.delete_state(state)

    if (
        saved_state is None
        or saved_state.is_expired()
        or saved_state.provider != provider.value
    ):
        return redirect_to_frontend(provider.value, "error", "invalid_state")

    if error is not None:
        return redirect_to_frontend(provider.value, "error", error)

    if code is None:
        return redirect_to_frontend(provider.value, "error", "missing_code")

    try:
        oauth_token_manager.exchange_code_for_tokens(
            provider.value, code, saved_state.user_id
        )
    except IntegrationError as exchange_error:
        logger.warning(
            f"OAuth callback failed for user {saved_state.user_id} ({provider.value}): {exchange_error}"
        )
        return redirect_to_frontend(provider.value, "error", "token_exchange_failed")

    return redirect_to_frontend(provider.value, "connected", None)


def redirect_to_frontend(
    provider: str, result: str, reason: str | None
) -> RedirectResponse:
    params = {"calendar": result, "provider": provider}
    if reason is not None:
        params["reason"] = reason

    url = f"{config.FRONTEND_BASE_URL}/profile/settings?" + urlencode(params)
    return RedirectResponse(url)
