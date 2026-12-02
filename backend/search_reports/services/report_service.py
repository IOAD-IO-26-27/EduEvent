from search_reports.errors import AccessDeniedError, EventNotFoundError
from search_reports.models import Event
from search_reports.permissions import CurrentUser, IPermissions
from search_reports.repositories.report_repository import ReportRepository
from search_reports.schemas import DateRange, EventReport, SystemReport


class ReportService:

    def __init__(self, repository: ReportRepository, permissions: IPermissions):
        self._repository = repository
        self._permissions = permissions

    def getEventReport(self, eventId: int, user: CurrentUser) -> EventReport:
        # najpierw 404, potem 401 - kolejnosc jak na diagramie sekwencji
        event = self._repository.findEvent(eventId)
        if event is None:
            raise EventNotFoundError()

        if not self.canViewEventReport(event, user):
            raise AccessDeniedError()

        return self._repository.getEventStatistics(eventId)

    def getSystemReport(self, range: DateRange, user: CurrentUser) -> SystemReport:
        # raport calego systemu widzi tylko admin
        if not self._permissions.hasPermission(user, "admin"):
            raise AccessDeniedError()

        return self._repository.getSystemStatistics(range)

    def canViewEventReport(self, event: Event, user: CurrentUser) -> bool:
        # raport widzi organizator wydarzenia albo admin
        if event.creatorId == user.id:
            return True
        return self._permissions.hasPermission(user, "admin")
