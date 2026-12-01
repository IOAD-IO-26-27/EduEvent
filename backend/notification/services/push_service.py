from typing import Any

from notification.repository import NotificationRepository


class PushService:
    """Serwis logiki biznesowej zarządzający subskrypcjami Web Push."""

    def __init__(self, repository: NotificationRepository) -> None:
        self.repository = repository

    def register_subscription(
        self, user_id: int, sub: dict[str, Any]
    ) -> None:
        keys = sub["keys"]
        try:
            self.repository.save_push_subscription(
                user_id=user_id,
                endpoint=sub["endpoint"],
                auth=keys["auth"],
                p256dh=keys["p256dh"],
            )
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise

    def update_subscription(
        self, user_id: int, old_endpoint: str, sub: dict[str, Any]
    ) -> None:
        keys = sub["keys"]
        try:
            self.repository.update_push_subscription(
                user_id=user_id,
                old_endpoint=old_endpoint,
                endpoint=sub["endpoint"],
                auth=keys["auth"],
                p256dh=keys["p256dh"],
            )
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise

    def unregister_subscription(self, user_id: int, endpoint: str) -> None:
        try:
            self.repository.delete_push_subscription(
                user_id=user_id, endpoint=endpoint
            )
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise
