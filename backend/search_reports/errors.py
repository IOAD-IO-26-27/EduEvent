# Zglasza usluga, router zamienia je na 404 i 401


class EventNotFoundError(Exception):
    pass


class AccessDeniedError(Exception):
    pass
