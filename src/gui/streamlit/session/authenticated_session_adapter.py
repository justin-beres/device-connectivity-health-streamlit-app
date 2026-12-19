"""Streamlit session-state adapter for authenticated application sessions."""

from collections.abc import MutableMapping

from src.domain.security.authenticated_session import AuthenticatedSession


AUTH_SESSION_KEY = "device_connectivity.authenticated_session"
AUTH_MESSAGE_KEY = "device_connectivity.auth_message"
LOGIN_WIDGET_PREFIX = "device_connectivity_auth"
CUSTOMER_SELECTION_KEY = "sensing_selected_tenant_name"


def get_authenticated_session(
        state: MutableMapping[str, object],
) -> AuthenticatedSession | None:
    session = state.get(AUTH_SESSION_KEY)
    if isinstance(session, AuthenticatedSession):
        return session
    if session is not None:
        clear_authenticated_session(state)
    return None


def store_authenticated_session(
        state: MutableMapping[str, object],
        session: AuthenticatedSession,
) -> None:
    state[AUTH_SESSION_KEY] = session


def clear_authenticated_session(
        state: MutableMapping[str, object],
) -> None:
    state.pop(AUTH_SESSION_KEY, None)
    state.pop("session_context", None)
    state.pop(CUSTOMER_SELECTION_KEY, None)
    for key in (
            "auth_user_name",
            "auth_pwd",
            f"{LOGIN_WIDGET_PREFIX}_email",
            f"{LOGIN_WIDGET_PREFIX}_password",
            f"{LOGIN_WIDGET_PREFIX}_sign_in_button",
            f"{LOGIN_WIDGET_PREFIX}_login_form",
    ):
        state.pop(key, None)
    for key in tuple(state):
        if key.startswith("device_connectivity.protected."):
            state.pop(key, None)
