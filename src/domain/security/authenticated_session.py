"""Application-owned authenticated session value."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True, slots=True)
class AuthenticatedSession:
    firebase_uid: str
    email: str
    created_at_utc: datetime
    expires_at_utc: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.firebase_uid, str) or not self.firebase_uid.strip():
            raise ValueError("A session requires a Firebase UID.")
        if not isinstance(self.email, str) or not self.email.strip():
            raise ValueError("A session requires an email address.")
        for value in (self.created_at_utc, self.expires_at_utc):
            if (
                    not isinstance(value, datetime)
                    or value.tzinfo is None
                    or value.utcoffset() is None
                    or value.utcoffset().total_seconds() != 0
            ):
                raise ValueError("Session timestamps must be UTC-aware.")
        if self.expires_at_utc <= self.created_at_utc:
            raise ValueError("A session must expire after it is created.")
