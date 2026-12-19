"""Platform administrator allowlist policy."""


def is_authorized_administrator(
        firebase_uid: str,
        authorized_uids: frozenset[str],
) -> bool:
    """Return whether a Firebase identity is explicitly approved."""
    return (
        isinstance(firebase_uid, str)
        and bool(firebase_uid.strip())
        and firebase_uid in authorized_uids
    )
