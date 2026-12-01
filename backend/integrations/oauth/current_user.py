from fastapi import Header, HTTPException

permissionsProvider = None


def setPermissionsProvider(provider) -> None:
    global permissionsProvider
    permissionsProvider = provider


def getCurrentUserId(authorization: str = Header(None)) -> int:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="User must be logged in")

    if permissionsProvider is None:
        raise HTTPException(
            status_code=500, detail="Permissions provider (Module 3) is not configured"
        )

    token = authorization.removeprefix("Bearer ")
    currentUser = permissionsProvider.get_current_user(token)
    return currentUser.id
