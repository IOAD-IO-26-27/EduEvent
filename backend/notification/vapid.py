from dataclasses import dataclass
import logging
import os
from typing import Any

from pywebpush import WebPushException, webpush

logger = logging.getLogger(__name__)


class SubscriptionExpiredError(Exception):
    """Subskrypcja Web Push wygasła lub została usunięta po stronie przeglądarki (404/410)."""


@dataclass(frozen=True)
class VapidConfig:
    """Konfiguracja kluczy VAPID ładowana wyłącznie ze zmiennych środowiskowych."""

    public_key: str
    private_key: str
    subject: str

    @property
    def is_configured(self) -> bool:
        return bool(self.private_key and self.subject)


def load_vapid_config() -> VapidConfig:
    return VapidConfig(
        public_key=os.getenv("VAPID_PUBLIC_KEY", "").strip(),
        private_key=os.getenv("VAPID_PRIVATE_KEY", "").strip(),
        subject=os.getenv("VAPID_SUBJECT", "mailto:admin@eduevent.test").strip(),
    )


def send_web_push_notification(
    subscription: dict[str, Any],
    payload: str,
    vapid_config: VapidConfig | None = None,
) -> bool:
    """Szyfruje ładunek Web Push (VAPID + klucze p256dh/auth) i wysyła go do przeglądarki."""
    config = vapid_config if vapid_config is not None else load_vapid_config()
    if not config.is_configured:
        logger.warning(
            "VAPID_PRIVATE_KEY or VAPID_SUBJECT is not configured; skipping Web Push."
        )
        return False

    endpoint = subscription["endpoint"]
    subscription_info = {
        "endpoint": endpoint,
        "keys": {
            "p256dh": subscription["p256dh"],
            "auth": subscription["auth"],
        },
    }

    try:
        webpush(
            subscription_info=subscription_info,
            data=payload,
            vapid_private_key=config.private_key,
            vapid_claims={"sub": config.subject},
        )
        return True
    except WebPushException as exc:
        status_code = getattr(exc.response, "status_code", None)
        if status_code in (404, 410):
            raise SubscriptionExpiredError(
                f"Push subscription expired (HTTP {status_code}): {endpoint}"
            ) from exc
        logger.error(
            "Web Push delivery failed for endpoint=%s (status=%s): %s",
            endpoint,
            status_code,
            exc,
        )
        return False
