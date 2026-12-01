from datetime import datetime, timezone

from integrations.common.models import EventData

MAX_LINE_BYTES = 75


class ICalGeneratorService:
    def generate_ics_file(self, event_data: EventData) -> bytes:
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//EduEvent//Integrations//PL",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
            "BEGIN:VEVENT",
            f"UID:event-{event_data.event_id}@eduevent",
            f"DTSTAMP:{self._format_date(datetime.now(timezone.utc))}",
            f"DTSTART:{self._format_date(event_data.start_timestamp)}",
            f"DTEND:{self._format_date(event_data.end_timestamp)}",
            f"SUMMARY:{self._escape_text(event_data.title)}",
        ]
        if event_data.description:
            lines.append(f"DESCRIPTION:{self._escape_text(event_data.description)}")
        if event_data.location_name:
            lines.append(f"LOCATION:{self._escape_text(event_data.location_name)}")
        lines.append("END:VEVENT")
        lines.append("END:VCALENDAR")

        content = ""
        for line in lines:
            content += self._fold_line(line) + "\r\n"
        return content.encode("utf-8")

    def _format_date(self, value: datetime) -> str:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def _escape_text(self, text: str) -> str:
        text = text.replace("\\", "\\\\")
        text = text.replace(";", "\\;")
        text = text.replace(",", "\\,")
        text = text.replace("\r\n", "\\n")
        text = text.replace("\n", "\\n")
        return text

    def _fold_line(self, line: str) -> str:
        parts = []
        current = ""
        for char in line:
            if len((current + char).encode("utf-8")) > MAX_LINE_BYTES:
                parts.append(current)
                current = " " + char
            else:
                current += char
        parts.append(current)
        return "\r\n".join(parts)
