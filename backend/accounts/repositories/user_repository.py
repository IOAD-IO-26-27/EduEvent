from sqlalchemy import or_, select

from accounts.models import RegisterMethod, User
from accounts.repositories.base import BaseRepository


class UserRepository(BaseRepository):

    def findById(self, id: int) -> User | None:
        return self._session.get(User, id)

    def findByIds(self, ids: list[int]) -> list[User]:
        return list(self._session.scalars(select(User).where(User.id.in_(ids))))

    def findByEmail(self, email: str) -> User | None:
        return self._session.scalars(select(User).where(User.email == email)).first()

    def existsByEmailOrUsername(self, email: str, username: str) -> bool:
        query = select(User.id).where(
            or_(User.email == email, User.username == username)
        )
        return self._session.scalars(query).first() is not None

    def add(self, user: User) -> User:
        # zapisuje też powiązane passwords i user_register_methods
        self._session.add(user)
        self._session.flush()
        return user

    def getRegisterMethod(self, name: str) -> RegisterMethod:
        # TODO(architekci): db.sql nie wstawia żadnych wierszy do register_methods,
        #  więc przy pierwszej rejestracji tworzymy brakujący wiersz 'password'.
        #  Lepiej dodać go w db.sql:
        #  INSERT INTO register_methods (name) VALUES ('password');
        method = self._session.scalars(
            select(RegisterMethod).where(RegisterMethod.name == name)
        ).first()
        if method is None:
            method = RegisterMethod(name=name)
            self._session.add(method)
            self._session.flush()
        return method
