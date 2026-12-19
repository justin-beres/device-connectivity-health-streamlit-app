"""Trusted server-side authentication and administrator configuration."""

from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Any

from src.infrastructure.config.secret_provider import (
    EnvSecretProvider,
    FallbackSecretProvider,
    SecretProvider,
    StreamlitSecretProvider,
)


DEFAULT_SESSION_TIMEOUT_SECONDS = 900


class AuthenticationConfigurationError(ValueError):
    """Authentication configuration is missing or invalid."""


@dataclass(frozen=True, slots=True)
class AuthenticationConfig:
    firebase_api_key: str
    authorized_firebase_uids: frozenset[str]
    session_timeout_seconds: int = DEFAULT_SESSION_TIMEOUT_SECONDS


def load_authentication_config(
        *,
        project_root: Path | None = None,
) -> AuthenticationConfig:
    root = project_root or Path(__file__).resolve().parents[3]
    provider: SecretProvider = FallbackSecretProvider(
        StreamlitSecretProvider(),
        EnvSecretProvider(
            env_path=root / ".env",
            require_env_file=False,
        ),
    )
    try:
        api_key = provider.get_required("FIREBASE_API_KEY")
    except (RuntimeError, ValueError) as exc:
        raise AuthenticationConfigurationError(
            "FIREBASE_API_KEY is missing or invalid."
        ) from exc

    authorized_uids = _parse_authorized_uids(
        _trusted_setting("AUTHORIZED_FIREBASE_UIDS")
    )
    timeout_seconds = _parse_timeout(
        _trusted_setting("SESSION_TIMEOUT_SECONDS")
    )

    return AuthenticationConfig(
        firebase_api_key=api_key,
        authorized_firebase_uids=authorized_uids,
        session_timeout_seconds=timeout_seconds,
    )


def _trusted_setting(name: str) -> Any:
    try:
        import streamlit as st
        value = st.secrets.get(name)
    except Exception:
        value = None
    if value is not None:
        return value
    return os.getenv(name)


def _parse_authorized_uids(value: Any) -> frozenset[str]:
    if isinstance(value, str):
        entries = value.split(",")
    elif isinstance(value, (list, tuple)):
        entries = value
    else:
        raise AuthenticationConfigurationError(
            "AUTHORIZED_FIREBASE_UIDS is missing or malformed."
        )

    if not entries:
        raise AuthenticationConfigurationError(
            "AUTHORIZED_FIREBASE_UIDS must contain at least one UID."
        )

    uids: list[str] = []
    for entry in entries:
        if not isinstance(entry, str) or not entry.strip():
            raise AuthenticationConfigurationError(
                "AUTHORIZED_FIREBASE_UIDS contains an invalid UID."
            )
        uid = entry.strip()
        if any(character.isspace() for character in uid):
            raise AuthenticationConfigurationError(
                "AUTHORIZED_FIREBASE_UIDS contains an invalid UID."
            )
        uids.append(uid)

    if len(set(uids)) != len(uids):
        raise AuthenticationConfigurationError(
            "AUTHORIZED_FIREBASE_UIDS contains duplicate entries."
        )
    return frozenset(uids)


def _parse_timeout(value: Any) -> int:
    if value is None:
        return DEFAULT_SESSION_TIMEOUT_SECONDS
    if isinstance(value, bool):
        raise AuthenticationConfigurationError(
            "SESSION_TIMEOUT_SECONDS must be a positive integer."
        )
    if isinstance(value, int):
        timeout = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]+", value.strip()):
        timeout = int(value.strip())
    else:
        raise AuthenticationConfigurationError(
            "SESSION_TIMEOUT_SECONDS must be a positive integer."
        )
    if timeout <= 0:
        raise AuthenticationConfigurationError(
            "SESSION_TIMEOUT_SECONDS must be a positive integer."
        )
    return timeout
