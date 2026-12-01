from fastapi import APIRouter, HTTPException

from integrations.common.models import Provider

router = APIRouter(prefix="/oauth")


@router.get("/{provider}/connect")
def connect(provider: Provider) -> dict:
    raise HTTPException(501, "Not implemented")


@router.get("/{provider}/callback")
def callback(
    provider: Provider,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    raise HTTPException(501, "Not implemented")
