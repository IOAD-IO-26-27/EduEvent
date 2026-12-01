from integrations.common.db import SessionLocal
from integrations.oauth.models import OAuthState, OAuthToken


class OAuthTokenRepository:
    def save_token(self, token: OAuthToken) -> None:
        with SessionLocal() as session:
            session.merge(token)
            session.commit()

    def find_by_user_and_provider(
        self, user_id: int, provider: str
    ) -> OAuthToken | None:
        with SessionLocal() as session:
            return (
                session.query(OAuthToken)
                .filter(OAuthToken.user_id == user_id, OAuthToken.provider == provider)
                .first()
            )

    def save_state(self, state: OAuthState) -> None:
        with SessionLocal() as session:
            session.add(state)
            session.commit()

    def find_state(self, state: str) -> OAuthState | None:
        with SessionLocal() as session:
            return session.get(OAuthState, state)

    def delete_state(self, state: str) -> None:
        with SessionLocal() as session:
            session.query(OAuthState).filter(OAuthState.state == state).delete()
            session.commit()
