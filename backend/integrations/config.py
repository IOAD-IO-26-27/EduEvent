from dataclasses import dataclass


@dataclass
class Settings:
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_sender: str
    app_base_url: str


def load_settings() -> Settings:
    pass
