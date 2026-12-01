from abc import ABC

from sqlalchemy.orm import Session


class BaseRepository(ABC):
    # wszystkie repozytoria w jednym żądaniu dostają tę samą sesję,
    # więc commit() / rollback() obejmuje zmiany ze wszystkich naraz (jedna transakcja)

    def __init__(self, session: Session):
        self._session = session

    def commit(self):
        self._session.commit()

    def rollback(self):
        self._session.rollback()
