from accounts.routers.admin_user_router import router as adminUserRouter
from accounts.routers.auth_router import router as authRouter
from accounts.routers.user_router import router as userRouter

# TODO(architekci): routery Modułu 3 do podpięcia w backend/main.py. Ścieżki są
#  takie jak w openapi.yml (/auth/login, /user, ...). W openapi.yml adres serwera
#  kończy się na /v1 i frontend Modułu 2 woła http://localhost:8000/v1/..., więc
#  proponujemy podpiąć je z prefiksem /v1:
#      from accounts.routers import routers as accountsRouters
#      for router in accountsRouters:
#          app.include_router(router, prefix="/v1")
routers = [authRouter, userRouter, adminUserRouter]
