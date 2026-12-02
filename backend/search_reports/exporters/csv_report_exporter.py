import csv
import io

from search_reports.exporters.report_exporter import IReportExporter
from search_reports.schemas import AttendanceRow, EventReport, ExportFile, SystemReport

ATTENDANCE_HEADER = ["imie", "nazwisko", "login", "rezerwa", "anulowany", "obecny"]

# imiona gosci wpisuja obce osoby, a Excel tekst od tych znakow traktuje jak formule
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


class CsvReportExporter(IReportExporter):

    def renderEventReport(
        self, report: EventReport, rows: list[AttendanceRow]
    ) -> ExportFile:
        lines = self._statisticLines(report)
        # pusty wiersz oddziela statystyki od listy obecnosci
        lines.append([])
        lines.append(ATTENDANCE_HEADER)
        for row in rows:
            lines.append(
                [
                    self._safeText(row.name),
                    self._safeText(row.surname),
                    self._safeText(row.username),
                    self._yesNo(row.reserve),
                    self._yesNo(row.canceled),
                    self._yesNo(row.attended),
                ]
            )
        return self._toFile(lines)

    def renderSystemReport(self, report: SystemReport) -> ExportFile:
        return self._toFile(self._statisticLines(report))

    def _statisticLines(self, report: EventReport | SystemReport) -> list[list]:
        # nazwy pol takie same jak w JSON-ie z kontraktu
        return [[name, value] for name, value in report.model_dump().items()]

    def _safeText(self, value: str | None) -> str | None:
        if value is not None and value.startswith(FORMULA_START):
            return "'" + value
        return value

    def _yesNo(self, value: bool) -> str:
        if value:
            return "tak"
        return "nie"

    def _toFile(self, lines: list[list]) -> ExportFile:
        buffer = io.StringIO()
        # srednik, bo polski Excel domyslnie tak dzieli kolumny;
        # None modul csv sam zapisuje jako pusta komorke
        writer = csv.writer(buffer, delimiter=";")
        writer.writerows(lines)
        # BOM na poczatku, inaczej Excel psuje polskie znaki w imionach
        content = buffer.getvalue().encode("utf-8-sig")
        return ExportFile(content=content, contentType="text/csv")
