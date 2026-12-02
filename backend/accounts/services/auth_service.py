import logging
from datetime import timedelta
from accounts import config
from accounts.models import (
    LoginHistoryEntry,
    Password,
    PasswordResetRequest,
    User,
    utcnow,
)
from accounts.repositories.login_history_repository import LoginHistoryRepository
from accounts.repositories.password_reset_repository import PasswordResetRepository
from accounts.repositories.user_repository import UserRepository
from accounts.schemas import RegisterRequest, TokenPair
from accounts.security import InvalidTokenError, passwordHasher, tokenService

logger = logging.getLogger(__name__)


class InvalidCredentialsError(Exception):
    pass


class UserAlreadyExistsError(Exception):
    pass


class InvalidResetRequestError(Exception):
    pass


class AuthService:

    def __init__(self, session):
        self._users = UserRepository(session)
        self._history = LoginHistoryRepository(session)
        self._resetRequests = PasswordResetRepository(session)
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
        allowed = user.canLogin()
        if not ok:
            self._registerFailedAttempt(user, ip)
            raise InvalidCredentialsError()

        if not allowed:
            # dobre hasło, ale konto zablokowane albo dezaktywowane
            self._history.add(
                LoginHistoryEntry(userId=user.id, method="password", success=False)
            )
            self._users.commit()
            raise InvalidCredentialsError()

        self._history.add(
            LoginHistoryEntry(userId=user.id, method="password", success=True)
        )
        self._history.trimToLimit(user.id, config.LOGIN_HISTORY_LIMIT)
        pair = tokenService.issuePair(user)
        self._users.commit()
        return pair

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

    def requestPasswordReset(self, email: str):
        user = self._users.findByEmail(email)
        # brak konta: nic nie robimy, a endpoint i tak zwraca 200,
        # żeby nie dało się sprawdzić, czy dany e-mail jest w systemie
        if user is None or not user.isActive():
            return

        request = PasswordResetRequest(userId=user.id)
        self._resetRequests.add(request)
        self._users.commit()

        # TODO(architekci): openapi.yml przesyła requestId, a w tabeli
        #  password_reset_requests jest tylko id INT, więc w linku idzie kolejny
        #  numer żądania - łatwy do zgadnięcia. Bezpieczniej byłoby dodać kolumnę
        #  z losowym tokenem (np. token TEXT UNIQUE) i wysyłać go zamiast id.
        resetToken = str(request.id)

        # TODO(architekci): IMailGateway jest w Module 5 (branch p1-external,
        #  integrations/dependencies.py -> mailGateway). Na naszym branchu tego
        #  modułu nie ma, więc do czasu scalenia requestId trafia tylko do logów.
        try:
            from integrations.dependencies import mailGateway
        except ImportError:
            logger.warning(
                "Brak Modułu 5 - requestId resetu hasła dla %s: %s",
                user.email,
                resetToken,
            )
            return
        mailGateway.sendPasswordResetEmail(user.email, resetToken)

    def confirmPasswordReset(self, requestId: str, newPassword: str):
        if not requestId.isdigit():
            raise InvalidResetRequestError()

        request = self._resetRequests.findActive(int(requestId))
        validSince = utcnow() - timedelta(minutes=config.PASSWORD_RESET_VALID_MINUTES)
        # nie ma takiego żądania, zostało już wykorzystane albo ma ponad 15 minut
        if request is None or request.timestamp < validSince:
            raise InvalidResetRequestError()

        user = self._users.findById(request.userId)
        newHash = passwordHasher.hash(newPassword)
        if user.password is None:
            user.password = Password(hash=newHash)
        else:
            user.password.hash = newHash
        user.touch()
        # wykorzystane żądanie i pozostałe aktywne żądania tego konta
        # przestają działać
        self._resetRequests.deactivateAllForUser(user.id)
        self._users.commit()

    def _registerFailedAttempt(self, user: User, ip: str | None):
        self._history.add(
            LoginHistoryEntry(userId=user.id, method="password", success=False)
        )
        # TODO(architekci): po ręcznym odblokowaniu przez administratora nieudane
        #  próby sprzed odblokowania (z tego samego okna czasowego) nadal się liczą,
        #  więc jedna pomyłka może od razu znów zablokować konto - do uzgodnienia
        failed = self._history.countFailedSince(user.id, utcnow() - self._lockWindow)
        if failed >= self._lockThreshold:
            user.lock()
        self._users.commit()
