from datetime import datetime, timezone

from integrations.common.models import EventData

MAX_LINE_BYTES = 75


class ICalGeneratorService:
    def generateICSFile(self, eventData: EventData) -> bytes:
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//EduEvent//Integrations//PL",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
            "BEGIN:VEVENT",
            f"UID:event-{eventData.eventId}@eduevent",
            f"DTSTAMP:{self._formatDate(datetime.now(timezone.utc))}",
            f"DTSTART:{self._formatDate(eventData.startTimestamp)}",
            f"DTEND:{self._formatDate(eventData.endTimestamp)}",
            f"SUMMARY:{self._escapeText(eventData.title)}",
        ]
        if eventData.description:
            lines.append(f"DESCRIPTION:{self._escapeText(eventData.description)}")
        if eventData.locationName:
            lines.append(f"LOCATION:{self._escapeText(eventData.locationName)}")
        lines.append("END:VEVENT")
        lines.append("END:VCALENDAR")

        content = ""
        for line in lines:
            content += self._foldLine(line) + "\r\n"
        return content.encode("utf-8")

    def _formatDate(self, value: datetime) -> str:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def _escapeText(self, text: str) -> str:
        text = text.replace("\\", "\\\\")
        text = text.replace(";", "\\;")
        text = text.replace(",", "\\,")
        text = text.replace("\r\n", "\\n")
        text = text.replace("\n", "\\n")
        return text

    def _foldLine(self, line: str) -> str:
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
