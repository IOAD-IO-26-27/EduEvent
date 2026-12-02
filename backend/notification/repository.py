from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


class NotificationRepository:
    """Warstwa dostępu do danych (Data Access Layer) dla Modułu 7."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def find_notifications_by_user_id(
        self, user_id: int, offset: int, limit: int
    ) -> list[dict[str, Any]]:
        query = text("""
            SELECT n.id, n.title, n.detail, n.timestamp, un.read
            FROM user_notifications un
            JOIN notifications n ON n.id = un.notification_id
            WHERE un.user_id = :user_id
            ORDER BY n.timestamp DESC, n.id DESC
            OFFSET :offset LIMIT :limit
            """)
        rows = self.db.execute(
            query, {"user_id": user_id, "offset": offset, "limit": limit}
        ).mappings()
        return [dict(row) for row in rows]

    def count_notifications_by_user_id(self, user_id: int) -> int:
        query = text("""
            SELECT COUNT(*)
            FROM user_notifications
            WHERE user_id = :user_id
            """)
        result = self.db.execute(query, {"user_id": user_id}).scalar_one()
        return int(result)

    def update_read_flags(self, user_id: int, updates: list[dict[str, Any]]) -> None:
        query = text("""
            UPDATE user_notifications
            SET read = :read
            WHERE user_id = :user_id AND notification_id = :notification_id
            """)
        for item in updates:
            self.db.execute(
                query,
                {
                    "user_id": user_id,
                    "notification_id": item["notificationId"],
                    "read": item["read"],
                },
            )

    def create_notification_for_users(
        self, user_ids: list[int], title: str, detail: str | None = None
    ) -> int | None:
        if not user_ids:
            return None

        insert_notif = text("""
            INSERT INTO notifications (title, detail)
            VALUES (:title, :detail)
            RETURNING id
            """)
        notification_id = int(
            self.db.execute(
                insert_notif, {"title": title, "detail": detail}
            ).scalar_one()
        )

        insert_user_notif = text("""
            INSERT INTO user_notifications (notification_id, user_id, read)
            VALUES (:notification_id, :user_id, FALSE)
            ON CONFLICT (notification_id, user_id) DO NOTHING
            """)
        for uid in set(user_ids):
            self.db.execute(
                insert_user_notif,
                {"notification_id": notification_id, "user_id": uid},
            )
        return notification_id

    def get_settings(self, user_id: int) -> bool:
        query = text("""
            SELECT email_notifications
            FROM user_settings
            WHERE user_id = :user_id
            """)
        row = self.db.execute(query, {"user_id": user_id}).scalar_one_or_none()
        return bool(row) if row is not None else False

    def get_users_with_email_enabled(self, user_ids: list[int]) -> list[int]:
        if not user_ids:
            return []
        query = text("""
            SELECT user_id
            FROM user_settings
            WHERE user_id = ANY(:user_ids) AND email_notifications = TRUE
            """)
        rows = self.db.execute(query, {"user_ids": list(set(user_ids))}).scalars()
        return [int(uid) for uid in rows]

    def get_opted_in_user_emails(self, user_ids: list[int]) -> list[str]:
        if not user_ids:
            return []
        query = text("""
            SELECT u.email
            FROM users u
            JOIN user_settings s ON s.user_id = u.id
            WHERE u.id = ANY(:user_ids)
              AND s.email_notifications = TRUE
              AND u.deactivate_timestamp IS NULL
            """)
        rows = self.db.execute(query, {"user_ids": list(set(user_ids))}).scalars()
        return [str(email) for email in rows if email]

    def save_settings(self, user_id: int, email_notifications: bool) -> None:
        query = text("""
            INSERT INTO user_settings (user_id, email_notifications)
            VALUES (:user_id, :email_notifications)
            ON CONFLICT (user_id)
            DO UPDATE SET email_notifications = EXCLUDED.email_notifications
            """)
        self.db.execute(
            query,
            {"user_id": user_id, "email_notifications": email_notifications},
        )

    def save_push_subscription(
        self, user_id: int, endpoint: str, auth: str, p256dh: str
    ) -> None:
        query = text("""
            INSERT INTO user_push_subscriptions (endpoint, user_id, auth, p256dh)
            VALUES (:endpoint, :user_id, :auth, :p256dh)
            ON CONFLICT (endpoint)
            DO UPDATE SET
                user_id = EXCLUDED.user_id,
                auth = EXCLUDED.auth,
                p256dh = EXCLUDED.p256dh
            """)
        self.db.execute(
            query,
            {
                "endpoint": endpoint,
                "user_id": user_id,
                "auth": auth,
                "p256dh": p256dh,
            },
        )

    def update_push_subscription(
        self,
        user_id: int,
        old_endpoint: str,
        endpoint: str,
        auth: str,
        p256dh: str,
    ) -> None:
        self.delete_push_subscription(user_id=user_id, endpoint=old_endpoint)
        self.save_push_subscription(
            user_id=user_id, endpoint=endpoint, auth=auth, p256dh=p256dh
        )

    def delete_push_subscription(self, user_id: int, endpoint: str) -> None:
        query = text("""
            DELETE FROM user_push_subscriptions
            WHERE user_id = :user_id AND endpoint = :endpoint
            """)
        self.db.execute(query, {"user_id": user_id, "endpoint": endpoint})

    def get_push_subscriptions_by_user_ids(
        self, user_ids: list[int]
    ) -> list[dict[str, Any]]:
        if not user_ids:
            return []
        query = text("""
            SELECT endpoint, user_id, auth, p256dh
            FROM user_push_subscriptions
            WHERE user_id = ANY(:user_ids)
            """)
        rows = self.db.execute(query, {"user_ids": list(set(user_ids))}).mappings()
        return [dict(row) for row in rows]

    def filter_registered_user_ids(self, user_ids: list[int]) -> list[int]:
        if not user_ids:
            return []
        query = text("""
            SELECT id
            FROM users
            WHERE id = ANY(:user_ids) AND deactivate_timestamp IS NULL
            """)
        rows = self.db.execute(query, {"user_ids": list(set(user_ids))}).scalars()
        return [int(uid) for uid in rows]
