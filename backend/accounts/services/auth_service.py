from datetime import timedelta
from accounts import config
from accounts.models import LoginHistoryEntry, Password, User, utcnow
from accounts.repositories.login_history_repository import LoginHistoryRepository
from accounts.repositories.user_repository import UserRepository
from accounts.schemas import RegisterRequest, TokenPair
from accounts.security import InvalidTokenError, passwordHasher, tokenService


class InvalidCredentialsError(Exception):
    pass


class UserAlreadyExistsError(Exception):
    pass


class AuthService:

    def __init__(self, session):
        self._users = UserRepository(session)
        self._history = LoginHistoryRepository(session)
        self._lockThreshold = config.LOGIN_LOCK_THRESHOLD
        self._lockWindow = timedelta(minutes=config.LOGIN_LOCK_WINDOW_MINUTES)

    def register(self, data: RegisterRequest) -> TokenPair:
        if self._users.existsByEmailOrUsername(data.email, data.username):
            raise UserAlreadyExistsError()

        user = User(
            email=data.email,
            username=data.username,
            name=data.name,
            surname=data.surname,
        )
        user.password = Password(hash=passwordHasher.hash(data.password))
        user.registerMethods = [self._users.getRegisterMethod("password")]
        self._users.add(user)
        self._users.commit()
        return tokenService.issuePair(user)

    def authenticate(self, email: str, password: str, ip: str | None) -> TokenPair:
        # TODO(architekci): adres ip nie jest zapisywany, bo w db.sql tabela
        #  login_history nie ma kolumny ip (szczegóły w models.py)
        user = self._users.findByEmail(email)
        if user is None:
            raise InvalidCredentialsError()

        ok = user.password is not None and passwordHasher.verify(
            password, user.password.hash
        )
        if not ok:
            self._registerFailedAttempt(user)
            raise InvalidCredentialsError()

        if not user.canLogin():
            self._saveAttempt(user, success=False)
            self._users.commit()
            raise InvalidCredentialsError()

        self._saveAttempt(user, success=True)
        self._users.commit()
        return tokenService.issuePair(user)

    def refresh(self, refreshToken: str) -> TokenPair:
        try:
            claims = tokenService.decodeRefresh(refreshToken)
        except InvalidTokenError:
            raise InvalidCredentialsError()

        user = self._users.findById(claims.sub)
        if user is None or not user.canLogin():
            raise InvalidCredentialsError()
        return tokenService.issuePair(user)

    def logout(self, userId: int):
        tokenService.revokeUserTokens(userId)

    def _saveAttempt(self, user: User, success: bool):
        self._history.add(
            LoginHistoryEntry(userId=user.id, method="password", success=success)
        )
        self._history.trimToLimit(user.id, config.LOGIN_HISTORY_LIMIT)

    def _registerFailedAttempt(self, user: User):
        self._saveAttempt(user, success=False)
        failed = self._history.countFailedSince(user.id, utcnow() - self._lockWindow)
        if failed >= self._lockThreshold:
            user.lock()
        self._users.commit()
