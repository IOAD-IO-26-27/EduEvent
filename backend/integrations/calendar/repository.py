from integrations.calendar.models import CalendarSyncTask
from integrations.common.db import SessionLocal


class CalendarSyncRepository:
    def findByEventAndUser(
        self, event_id: int, user_id: int, provider: str
    ) -> CalendarSyncTask | None:
        with SessionLocal() as session:
            return (
                session.query(CalendarSyncTask)
                .filter(
                    CalendarSyncTask.event_id == event_id,
                    CalendarSyncTask.user_id == user_id,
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
                CalendarSyncTask.task_id == task.task_id
            ).delete()
            session.commit()
