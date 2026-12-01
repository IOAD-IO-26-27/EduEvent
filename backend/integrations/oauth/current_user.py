from fastapi import Header, HTTPException


def get_current_user_id(authorization: str = Header(None)) -> int:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="User must be logged in")

    token = authorization.removeprefix("Bearer ")
    if not token.isdigit():
        raise HTTPException(status_code=401, detail="User must be logged in")

    return int(token)
