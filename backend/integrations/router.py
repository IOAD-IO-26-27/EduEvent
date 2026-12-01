from fastapi import APIRouter

from integrations.oauth.controller import router as oauth_router

router = APIRouter(prefix="/integrations", tags=["integrations"])
router.include_router(oauth_router)
