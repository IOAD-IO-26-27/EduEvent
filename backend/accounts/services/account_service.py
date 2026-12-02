from accounts.models import User
from accounts.repositories.user_repository import UserRepository
from accounts.schemas import UserUpdate


class UserNotFoundError(Exception):
    pass


class AccountService:

    def __init__(self, session):
        self._users = UserRepository(session)

    def getProfile(self, userId: int) -> User:
        return self._users.findById(userId)

    def getPublicProfile(self, id: int) -> User:
        user = self._users.findById(id)
        if user is None or not user.isActive():
            raise UserNotFoundError()
        return user

    def updateProfile(self, userId: int, data: UserUpdate):
        user = self._users.findById(userId)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        user.touch()
        self._users.commit()
