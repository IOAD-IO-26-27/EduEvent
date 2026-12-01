from notification.repository import NotificationRepository


class SettingsService:
    """Serwis logiki biznesowej obsługujący preferencje powiadomień użytkownika."""

    def __init__(self, repository: NotificationRepository) -> None:
        self.repository = repository

    def get_user_settings(self, user_id: int) -> dict[str, bool]:
        email_enabled = self.repository.get_settings(user_id=user_id)
        return {"emailNotifications": email_enabled}

    def update_email_preference(self, user_id: int, enabled: bool) -> None:
        try:
            self.repository.save_settings(
                user_id=user_id, email_notifications=enabled
            )
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise
