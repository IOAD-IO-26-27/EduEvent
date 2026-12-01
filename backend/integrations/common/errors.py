class IntegrationError(Exception):
    pass


class TransientError(IntegrationError):
    pass


class PermanentError(IntegrationError):
    pass
