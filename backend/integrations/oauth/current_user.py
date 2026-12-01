from fastapi import Header, HTTPException

permissions_provider = None


def set_permissions_provider(provider) -> None:
    global permissions_provider
    permissions_provider = provider


def get_current_user_id(authorization: str = Header(None)) -> int:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="User must be logged in")

    if permissions_provider is None:
        raise HTTPException(
            status_code=500, detail="Permissions provider (Module 3) is not configured"
        )

    token = authorization.removeprefix("Bearer ")
    current_user = permissions_provider.get_current_user(token)
    return current_user.id
