from datetime import timedelta
from accounts import config
from accounts.security.password_hasher import PasswordHasher
from accounts.security.token_service import InvalidTokenError, TokenService

passwordHasher = PasswordHasher(config.PEPPER)

tokenService = TokenService(
    config.JWT_SECRET,
    timedelta(minutes=config.ACCESS_TOKEN_MINUTES),
    timedelta(days=config.REFRESH_TOKEN_DAYS),
    config.JWT_ALGORITHM,
)
