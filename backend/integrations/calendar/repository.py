from integrations.calendar.models import CalendarSyncTask
from integrations.common.db import SessionLocal


class CalendarSyncRepository:
    def findByEventAndUser(
        self, eventId: int, userId: int, provider: str
    ) -> CalendarSyncTask | None:
        with SessionLocal() as session:
            return (
                session.query(CalendarSyncTask)
                .filter(
                    CalendarSyncTask.eventId == eventId,
                    CalendarSyncTask.userId == userId,
                    CalendarSyncTask.provider == provider,
                )
                .first()
            )

    def saveTask(self, task: CalendarSyncTask) -> None:
        with SessionLocal() as session:
            session.merge(task)
            session.commit()

    def deleteTask(self, task: CalendarSyncTask) -> None:
        with SessionLocal() as session:
            session.query(CalendarSyncTask).filter(
                CalendarSyncTask.taskId == task.taskId
            ).delete()
            session.commit()
