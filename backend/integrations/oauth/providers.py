from integrations import config

PROVIDERS = {
    "google": {
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "scopes": "https://www.googleapis.com/auth/calendar.events",
        "client_id": config.GOOGLE_CLIENT_ID,
        "client_secret": config.GOOGLE_CLIENT_SECRET,
    },
    "microsoft": {
        "authorize_url": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        "token_url": "https://login.microsoftonline.com/common/oauth2/v2.0/token",
        "scopes": "offline_access https://graph.microsoft.com/Calendars.ReadWrite",
        "client_id": config.MICROSOFT_CLIENT_ID,
        "client_secret": config.MICROSOFT_CLIENT_SECRET,
    },
}


def get_redirect_uri(provider: str) -> str:
    return f"{config.BACKEND_BASE_URL}/integrations/oauth/{provider}/callback"
