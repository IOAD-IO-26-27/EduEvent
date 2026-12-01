import math
from datetime import datetime
from typing import Any

from notification.repository import NotificationRepository


class NotificationService:
    """Serwis logiki biznesowej dla powiadomień wewnętrznych (In-App)."""

    def __init__(self, repository: NotificationRepository) -> None:
        self.repository = repository

    def get_user_notifications(
        self, user_id: int, page: int = 1, size: int = 20
    ) -> dict[str, Any]:
        offset = (page - 1) * size
        total_items = self.repository.count_notifications_by_user_id(user_id)
        rows = self.repository.find_notifications_by_user_id(
            user_id=user_id, offset=offset, limit=size
        )

        total_pages = math.ceil(total_items / size) if total_items > 0 else 0
        items = [
            {
                "id": row["id"],
                "title": row["title"],
                "description": row["detail"],
                "timestamp": (
                    int(row["timestamp"].timestamp())
                    if isinstance(row["timestamp"], datetime)
                    else row["timestamp"]
                ),
                "read": bool(row["read"]),
            }
            for row in rows
        ]

        return {
            "data": items,
            "pagination": {
                "page": page,
                "size": size,
                "totalItems": total_items,
                "totalPages": total_pages,
                "hasNext": page < total_pages,
                "hasPrevious": page > 1,
            },
        }

    def update_read_statuses(
        self, user_id: int, updates: list[dict[str, Any]]
    ) -> None:
        try:
            self.repository.update_read_flags(user_id=user_id, updates=updates)
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise
