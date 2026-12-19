"""Absolute expiration policy for authenticated application sessions."""

from datetime import datetime, timedelta, timezone

from src.domain.security.authenticated_session import AuthenticatedSession
from src.domain.security.administrator_authorization import (
    is_authorized_administrator,
)


def create_authenticated_session(
        *,
        firebase_uid: str,
        email: str,
        session_timeout_seconds: int,
        now_utc: datetime,
) -> AuthenticatedSession:
    if (
            isinstance(session_timeout_seconds, bool)
            or not isinstance(session_timeout_seconds, int)
            or session_timeout_seconds <= 0
    ):
        raise ValueError("Session timeout must be a positive integer.")
    if now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise ValueError("The session clock must provide a timezone-aware time.")
    created_at_utc = now_utc.astimezone(timezone.utc)
    return AuthenticatedSession(
        firebase_uid=firebase_uid,
        email=email,
        created_at_utc=created_at_utc,
        expires_at_utc=created_at_utc + timedelta(seconds=session_timeout_seconds),
    )


def is_session_valid(
        session: object,
        *,
        authorized_uids: frozenset[str],
        now_utc: datetime,
) -> bool:
    if not isinstance(session, AuthenticatedSession):
        return False
    if now_utc.tzinfo is None or now_utc.utcoffset() is None:
        return False
    return (
        is_authorized_administrator(session.firebase_uid, authorized_uids)
        and bool(session.email.strip())
        and session.expires_at_utc > now_utc.astimezone(timezone.utc)
    )
