from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Table, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow():
    # w bazie kolumny TIMESTAMP bez strefy, trzymamy UTC
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


userRegisterMethods = Table(
    "user_register_methods",
    Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column("method_id", ForeignKey("register_methods.id"), primary_key=True),
)

userGroupAssignments = Table(
    "user_group_assignments",
    Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),
    Column("group_id", ForeignKey("user_groups.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(Text)
    allowLogin: Mapped[bool] = mapped_column("allow_login", Boolean, default=True)
    username: Mapped[str] = mapped_column(Text)
    name: Mapped[str | None] = mapped_column(Text)
    surname: Mapped[str | None] = mapped_column(Text)
    profileUrl: Mapped[str | None] = mapped_column("profile_url", Text)
    description: Mapped[str | None] = mapped_column(Text)
    createTimestamp: Mapped[datetime] = mapped_column(
        "create_timestamp", DateTime, default=utcnow
    )
    deactivateTimestamp: Mapped[datetime | None] = mapped_column(
        "deactivate_timestamp", DateTime
    )
    lastUpdateTimestamp: Mapped[datetime] = mapped_column(
        "last_update_timestamp", DateTime, default=utcnow
    )

    password: Mapped["Password | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    registerMethods: Mapped[list["RegisterMethod"]] = relationship(
        secondary=userRegisterMethods
    )
    groups: Mapped[list["UserGroup"]] = relationship(secondary=userGroupAssignments)
    permissions: Mapped[list["UserPermission"]] = relationship(
        cascade="all, delete-orphan"
    )

    def isActive(self):
        return self.deactivateTimestamp is None

    def canLogin(self):
        return self.allowLogin and self.isActive()

    def lock(self):
        self.allowLogin = False
        self.touch()

    def unlock(self):
        self.allowLogin = True
        self.touch()

    def deactivate(self, at):
        self.deactivateTimestamp = at
        self.touch(at)

    def touch(self, at=None):
        self.lastUpdateTimestamp = at or utcnow()


class Password(Base):
    __tablename__ = "passwords"

    userId: Mapped[int] = mapped_column(
        "user_id", ForeignKey("users.id"), primary_key=True
    )
    hash: Mapped[str] = mapped_column(Text)

    user: Mapped[User] = relationship(back_populates="password")


class RegisterMethod(Base):
    __tablename__ = "register_methods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text)


class LoginHistoryEntry(Base):
    __tablename__ = "login_history"
    # TODO(architekci): issue i ERD przewidują zapis adresu IP przy każdej próbie
    #  logowania, ale w db.sql tabela login_history nie ma kolumny ip, więc na razie
    #  go nie zapisujemy. Po dodaniu kolumny wystarczy dopisać tutaj:
    #  ip: Mapped[str | None] = mapped_column(Text)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    userId: Mapped[int] = mapped_column("user_id", ForeignKey("users.id"))
    method: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    success: Mapped[bool] = mapped_column(Boolean)


class PasswordResetRequest(Base):
    __tablename__ = "password_reset_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    userId: Mapped[int] = mapped_column("user_id", ForeignKey("users.id"))
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text)


class UserPermission(Base):
    __tablename__ = "user_permissions"

    userId: Mapped[int] = mapped_column(
        "user_id", ForeignKey("users.id"), primary_key=True
    )
    permissionId: Mapped[int] = mapped_column(
        "permission_id", ForeignKey("permissions.id"), primary_key=True
    )
    # TODO(architekci): w db.sql ta kolumna nazywa się "read", a w group_permissions
    #  "allow". Zakładamy, że to pomyłka i obie znaczą to samo: czy uprawnienie
    #  jest nadane (True) czy odebrane (False). Prosimy o potwierdzenie albo poprawkę.
    allow: Mapped[bool] = mapped_column("read", Boolean, default=False)

    permission: Mapped[Permission] = relationship(lazy="joined")


class UserGroup(Base):
    __tablename__ = "user_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    description: Mapped[str | None] = mapped_column(Text)

    permissions: Mapped[list["GroupPermission"]] = relationship()


class GroupPermission(Base):
    __tablename__ = "group_permissions"

    groupId: Mapped[int] = mapped_column(
        "group_id", ForeignKey("user_groups.id"), primary_key=True
    )
    permissionId: Mapped[int] = mapped_column(
        "permission_id", ForeignKey("permissions.id"), primary_key=True
    )
    allow: Mapped[bool] = mapped_column(Boolean, default=False)

    permission: Mapped[Permission] = relationship(lazy="joined")
