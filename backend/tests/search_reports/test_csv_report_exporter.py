import csv
import io

from search_reports.exporters.csv_report_exporter import CsvReportExporter
from search_reports.exporters.report_exporter import IReportExporter
from search_reports.schemas import AttendanceRow, EventReport, SystemReport


def readCsv(content: bytes) -> list[list[str]]:
    text = content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text), delimiter=";"))


def makeEventReport(guests=3):
    return EventReport(
        eventId=7,
        totalRegistered=10,
        totalReserve=2,
        totalCanceled=1,
        totalAttended=7,
        unregisteredGuestsAttended=guests,
    )


def makeSystemReport(activeUsers=None):
    return SystemReport(
        totalUsers=50,
        activeUsers=activeUsers,
        totalEvents=12,
        publishedEvents=9,
        totalRegistrations=120,
        totalAttendances=80,
    )


def test_exporter_implements_interface():
    assert isinstance(CsvReportExporter(), IReportExporter)


# raport wydarzenia


def test_event_report_has_csv_content_type():
    exported = CsvReportExporter().renderEventReport(makeEventReport(), [])

    assert exported.contentType == "text/csv"


def test_event_report_starts_with_statistics():
    exported = CsvReportExporter().renderEventReport(makeEventReport(), [])

    lines = readCsv(exported.content)
    assert lines[:6] == [
        ["eventId", "7"],
        ["totalRegistered", "10"],
        ["totalReserve", "2"],
        ["totalCanceled", "1"],
        ["totalAttended", "7"],
        ["unregisteredGuestsAttended", "3"],
    ]


def test_event_report_without_attendance_has_only_header():
    exported = CsvReportExporter().renderEventReport(makeEventReport(), [])

    lines = readCsv(exported.content)
    assert lines[6] == []
    assert lines[7] == ["imie", "nazwisko", "login", "rezerwa", "anulowany", "obecny"]
    assert len(lines) == 8


def test_event_report_writes_attendance_rows():
    rows = [
        AttendanceRow(
            name="Jan",
            surname="Kowalski",
            username="jkowalski",
            reserve=False,
            canceled=False,
            attended=True,
        ),
        AttendanceRow(
            name="Anna",
            surname="Nowak",
            username="anowak",
            reserve=True,
            canceled=True,
            attended=False,
        ),
    ]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    lines = readCsv(exported.content)
    assert lines[8:] == [
        ["Jan", "Kowalski", "jkowalski", "nie", "nie", "tak"],
        ["Anna", "Nowak", "anowak", "tak", "tak", "nie"],
    ]


def test_guest_without_account_has_empty_username():
    rows = [
        AttendanceRow(
            name="Ewa",
            surname="Gosc",
            username=None,
            reserve=False,
            canceled=False,
            attended=True,
        )
    ]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    lines = readCsv(exported.content)
    assert lines[8] == ["Ewa", "Gosc", "", "nie", "nie", "tak"]


def test_deleted_user_without_data_has_empty_cells():
    rows = [AttendanceRow(reserve=False, canceled=False, attended=False)]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    lines = readCsv(exported.content)
    assert lines[8] == ["", "", "", "nie", "nie", "nie"]


def test_missing_guest_count_is_empty_cell():
    exported = CsvReportExporter().renderEventReport(makeEventReport(guests=None), [])

    lines = readCsv(exported.content)
    assert lines[5] == ["unregisteredGuestsAttended", ""]


def test_polish_letters_survive_encoding():
    rows = [
        AttendanceRow(
            name="Łucja",
            surname="Żółkiewska",
            username="lzolkiewska",
            reserve=False,
            canceled=False,
            attended=True,
        )
    ]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    assert exported.content.startswith(b"\xef\xbb\xbf")
    lines = readCsv(exported.content)
    assert lines[8][:2] == ["Łucja", "Żółkiewska"]


def test_value_with_separator_is_quoted():
    rows = [
        AttendanceRow(
            name="Jan;Maria",
            surname="Kowalski",
            username="jmk",
            reserve=False,
            canceled=False,
            attended=True,
        )
    ]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    lines = readCsv(exported.content)
    assert lines[8][0] == "Jan;Maria"


def test_formula_in_name_gets_apostrophe():
    rows = [
        AttendanceRow(
            name="=1+1",
            surname="Kowalski",
            username=None,
            reserve=False,
            canceled=False,
            attended=True,
        )
    ]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    lines = readCsv(exported.content)
    assert lines[8][:3] == ["'=1+1", "Kowalski", ""]


def test_formula_start_checked_in_every_text_column():
    rows = [
        AttendanceRow(
            name="+48",
            surname="-Nowak",
            username="@admin",
            reserve=False,
            canceled=False,
            attended=True,
        )
    ]

    exported = CsvReportExporter().renderEventReport(makeEventReport(), rows)

    lines = readCsv(exported.content)
    assert lines[8][:3] == ["'+48", "'-Nowak", "'@admin"]


# raport systemowy


def test_system_report_has_csv_content_type():
    exported = CsvReportExporter().renderSystemReport(makeSystemReport())

    assert exported.contentType == "text/csv"


def test_system_report_has_only_statistics():
    exported = CsvReportExporter().renderSystemReport(makeSystemReport(activeUsers=20))

    lines = readCsv(exported.content)
    assert lines == [
        ["totalUsers", "50"],
        ["activeUsers", "20"],
        ["totalEvents", "12"],
        ["publishedEvents", "9"],
        ["totalRegistrations", "120"],
        ["totalAttendances", "80"],
    ]


def test_missing_active_users_is_empty_cell():
    exported = CsvReportExporter().renderSystemReport(makeSystemReport())

    lines = readCsv(exported.content)
    assert lines[1] == ["activeUsers", ""]
