from integrations.common.models import EventData


class ICalGeneratorService:
    def generate_ics_file(self, event_data: EventData) -> bytes:
        pass
