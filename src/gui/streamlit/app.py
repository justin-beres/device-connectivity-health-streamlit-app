"""Device Connectivity Status Streamlit application entry point."""

from datetime import UTC, datetime
import logging
from pathlib import Path
import sys
from typing import Any, Callable

import streamlit as st
from auth_firebase import (
    AuthenticationConfigurationError as PackageConfigurationError,
    AuthenticationSettings,
    build_authentication_container,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.application.security.session_policy import (
    create_authenticated_session,
    is_session_valid,
)
from src.domain.security.administrator_authorization import (
    is_authorized_administrator,
)
from src.domain.security.authenticated_session import AuthenticatedSession
from src.gui.streamlit.session.authenticated_session_adapter import (
    AUTH_MESSAGE_KEY,
    clear_authenticated_session,
    get_authenticated_session,
    store_authenticated_session,
)
from src.infrastructure.config.authentication_config import (
    AuthenticationConfig,
    AuthenticationConfigurationError,
    load_authentication_config,
)


_APP_NAME = "Alerta Home Device Connectivity"
_PATH_FILE_FAVICON = PROJECT_ROOT / "src/gui/streamlit/static/favicon/favicon.ico"
logger = logging.getLogger(__name__)


def configure_page(streamlit_api: Any = st) -> None:
    streamlit_api.set_page_config(
        page_title=_APP_NAME,
        page_icon=_PATH_FILE_FAVICON,
        layout="wide",
        initial_sidebar_state="collapsed",
    )


def run_app() -> None:
    run_application(
        streamlit_api=st,
        config_loader=load_authentication_config,
        authentication_builder=build_authentication_container,
        protected_renderer=render_protected_application,
        clock=lambda: datetime.now(UTC),
    )


def run_application(
        *,
        streamlit_api: Any,
        config_loader: Callable[[], AuthenticationConfig],
        authentication_builder: Callable[..., Any],
        protected_renderer: Callable[[], None],
        clock: Callable[[], datetime],
) -> None:
    """Run the application with an explicit protected-data boundary."""
    configure_page(streamlit_api)

    try:
        config = config_loader()
    except (AuthenticationConfigurationError, PackageConfigurationError) as exc:
        logger.error("Authentication configuration rejected: %s", type(exc).__name__)
        clear_authenticated_session(streamlit_api.session_state)
        streamlit_api.error(
            "Authentication configuration is invalid. Contact the application administrator."
        )
        streamlit_api.stop()
        return

    now_utc = clock()
    session: AuthenticatedSession | None = get_authenticated_session(
        streamlit_api.session_state
    )
    if session is not None:
        if session.expires_at_utc <= now_utc.astimezone(UTC):
            clear_authenticated_session(streamlit_api.session_state)
            streamlit_api.session_state[AUTH_MESSAGE_KEY] = "expired"
            session = None
        elif not is_session_valid(
                session,
                authorized_uids=config.authorized_firebase_uids,
                now_utc=now_utc,
        ):
            clear_authenticated_session(streamlit_api.session_state)
            streamlit_api.session_state[AUTH_MESSAGE_KEY] = "denied"
            session = None

    if session is None:
        message = streamlit_api.session_state.pop(AUTH_MESSAGE_KEY, None)
        if message == "expired":
            streamlit_api.info("Your session expired. Please sign in again.")
        elif message == "denied":
            streamlit_api.error("Access denied. Please sign in again.")

        try:
            authentication = authentication_builder(
                settings=AuthenticationSettings(
                    firebase_api_key=config.firebase_api_key,
                ),
                widget_key_prefix="device_connectivity_auth",
            )
        except PackageConfigurationError as exc:
            logger.error("Authentication setup rejected: %s", type(exc).__name__)
            streamlit_api.error(
                "Authentication is unavailable because configuration is invalid."
            )
            streamlit_api.stop()
            return

        result = authentication.login_form.render()
        if result is None or not result.success:
            streamlit_api.stop()
            return

        identity = result.identity
        if identity is None or not is_authorized_administrator(
                identity.uid,
                config.authorized_firebase_uids,
        ):
            clear_authenticated_session(streamlit_api.session_state)
            streamlit_api.error(
                "Access denied. This account is not authorized to use this application."
            )
            streamlit_api.stop()
            return

        authorized_session = create_authenticated_session(
            firebase_uid=identity.uid,
            email=identity.email,
            session_timeout_seconds=config.session_timeout_seconds,
            now_utc=clock(),
        )
        store_authenticated_session(
            streamlit_api.session_state,
            authorized_session,
        )
        streamlit_api.rerun()
        return

    if streamlit_api.sidebar.button(
            "Log out",
            key="device_connectivity.logout",
    ):
        clear_authenticated_session(streamlit_api.session_state)
        streamlit_api.rerun()
        return

    protected_renderer()


def render_protected_application() -> None:
    """Construct customer-data services only after the security gate."""
    from src.main.compose_root_config import load_runtime_config
    from src.main.compose_root_application import (
        AppContainer,
        build_application_container,
    )
    from src.main.streamlit_containers.compose_root_streamlit_sensing import (
        build_sensing_page_dependencies,
    )
    from src.gui.streamlit.screens.sensing.sensing_dependencies import (
        SensingPageDependencies,
    )
    from src.gui.streamlit.routing.router import render_router

    infrastructure = get_infrastructure_container()
    app_container: AppContainer = build_application_container(infrastructure)
    sensing_dependencies: SensingPageDependencies = (
        build_sensing_page_dependencies(app_container=app_container)
    )
    render_router(sensing_dependencies=sensing_dependencies)


@st.cache_resource
def get_infrastructure_container() -> Any:
    from src.main.compose_root_config import load_runtime_config
    from src.main.compose_root_infrastructure import build_infrastructure_container

    runtime = load_runtime_config()
    return build_infrastructure_container(
        settings=runtime.settings,
        app_config=runtime.app_config,
    )


if __name__ == "__main__":
    run_app()
