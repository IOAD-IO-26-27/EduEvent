class IntegrationError(Exception):
    pass


class TransientError(IntegrationError):
    pass


class PermanentError(IntegrationError):
    pass


class NoValidTokenError(PermanentError):
    pass


class EventNotFoundError(PermanentError):
    pass
