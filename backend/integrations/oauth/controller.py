from fastapi import APIRouter, HTTPException

from integrations.common.models import Provider

router = APIRouter(tags=["integrations"])


@router.get("/integrations/oauth/{provider}/connect")
def connect(provider: Provider):
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("/integrations/oauth/{provider}/callback")
def callback(
    provider: Provider, code: str = None, state: str = None, error: str = None
):
    raise HTTPException(status_code=501, detail="Not implemented")
