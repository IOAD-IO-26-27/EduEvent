from accounts.repositories.user_repository import UserRepository
from accounts.schemas import PublicProfile, UserProfile, UserUpdate


class UserNotFoundError(Exception):
    pass


class AccountService:

    def __init__(self, session):
        self._users = UserRepository(session)

    def getProfile(self, userId: int) -> UserProfile:
        user = self._users.findById(userId)
        return UserProfile.model_validate(user, from_attributes=True)

    def getPublicProfile(self, userId: int) -> PublicProfile:
        user = self._users.findById(userId)
        if user is None or not user.isActive():
            raise UserNotFoundError()
        return PublicProfile.model_validate(user, from_attributes=True)

    def updateProfile(self, userId: int, data: UserUpdate):
        user = self._users.findById(userId)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        user.touch()
        self._users.commit()
