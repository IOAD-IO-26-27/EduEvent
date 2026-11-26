from abc import ABC, abstractmethod

from search_reports.schemas import AttendanceRow, EventReport, ExportFile, SystemReport


# Nowy format eksportu = nowa klasa dziedziczaca po tym interfejsie
class IReportExporter(ABC):
    @abstractmethod
    def renderEventReport(
        self, report: EventReport, rows: list[AttendanceRow]
    ) -> ExportFile: ...

    @abstractmethod
    def renderSystemReport(self, report: SystemReport) -> ExportFile: ...
