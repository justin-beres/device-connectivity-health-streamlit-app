from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
import unittest
from unittest.mock import patch

from src.application.security.session_policy import (
    create_authenticated_session,
    is_session_valid,
)
from src.domain.security.administrator_authorization import (
    is_authorized_administrator,
)
from src.domain.security.authenticated_session import AuthenticatedSession
from src.gui.streamlit.app import run_application, render_protected_application
from src.gui.streamlit.session.authenticated_session_adapter import (
    AUTH_SESSION_KEY,
)
from src.infrastructure.config.authentication_config import (
    AuthenticationConfig,
    AuthenticationConfigurationError,
    DEFAULT_SESSION_TIMEOUT_SECONDS,
    _parse_authorized_uids,
    _parse_timeout,
    load_authentication_config,
)


NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
AUTHORIZED_UID = "platform-admin-uid"


class StopExecution(Exception):
    pass


class RerunExecution(Exception):
    pass


class SidebarStub:
    def __init__(self, *, logout: bool = False) -> None:
        self.logout = logout

    def button(self, label: str, *, key: str) -> bool:
        return self.logout


class StreamlitStub:
    def __init__(self, *, logout: bool = False) -> None:
        self.session_state: dict[str, object] = {}
        self.sidebar = SidebarStub(logout=logout)
        self.errors: list[str] = []
        self.infos: list[str] = []

    def set_page_config(self, **kwargs) -> None:
        pass

    def error(self, message: str) -> None:
        self.errors.append(message)

    def info(self, message: str) -> None:
        self.infos.append(message)

    def stop(self) -> None:
        raise StopExecution()

    def rerun(self) -> None:
        raise RerunExecution()


@dataclass(frozen=True)
class IdentityStub:
    uid: str
    email: str = "admin@example.test"


@dataclass(frozen=True)
class LoginResultStub:
    success: bool
    identity: IdentityStub | None


class LoginFormStub:
    def __init__(self, result: LoginResultStub | None) -> None:
        self.result = result

    def render(self):
        return self.result


@dataclass(frozen=True)
class AuthenticationContainerStub:
    login_form: LoginFormStub


def config_loader() -> AuthenticationConfig:
    return AuthenticationConfig(
        firebase_api_key="synthetic-api-key",
        authorized_firebase_uids=frozenset({AUTHORIZED_UID}),
        session_timeout_seconds=900,
    )


def run_with(
        *,
        streamlit_api: StreamlitStub | None = None,
        result: LoginResultStub | None = None,
        config=config_loader,
        now: datetime = NOW,
        protected=None,
):
    ui = streamlit_api or StreamlitStub()
    calls: list[str] = []

    def build_authentication(**kwargs):
        calls.append("authentication")
        return AuthenticationContainerStub(LoginFormStub(result))

    def render_protected():
        calls.append("protected")

    def load_config():
        return config()

    def clock():
        return now

    if protected is not None:
        render_protected = protected

    try:
        run_application(
            streamlit_api=ui,
            config_loader=load_config,
            authentication_builder=build_authentication,
            protected_renderer=render_protected,
            clock=clock,
        )
    except (StopExecution, RerunExecution):
        pass
    return ui, calls


class AdministratorAuthorizationTests(unittest.TestCase):
    def test_exact_uid_is_authorized(self) -> None:
        self.assertTrue(
            is_authorized_administrator(
                AUTHORIZED_UID,
                frozenset({AUTHORIZED_UID}),
            )
        )

    def test_unknown_or_case_mismatched_uid_is_denied(self) -> None:
        allowlist = frozenset({AUTHORIZED_UID})
        self.assertFalse(is_authorized_administrator("another-uid", allowlist))
        self.assertFalse(
            is_authorized_administrator(AUTHORIZED_UID.upper(), allowlist)
        )
        self.assertFalse(is_authorized_administrator("", allowlist))

    def test_email_alone_does_not_authorize(self) -> None:
        self.assertFalse(
            is_authorized_administrator(
                "admin@example.test",
                frozenset({AUTHORIZED_UID}),
            )
        )


class AuthenticationConfigurationTests(unittest.TestCase):
    def test_uid_list_accepts_multiple_exact_values(self) -> None:
        self.assertEqual(
            _parse_authorized_uids(["uid-one", "uid-two"]),
            frozenset({"uid-one", "uid-two"}),
        )

    def test_uid_list_accepts_comma_delimited_environment_value(self) -> None:
        self.assertEqual(
            _parse_authorized_uids("uid-one, uid-two"),
            frozenset({"uid-one", "uid-two"}),
        )

    def test_missing_empty_malformed_and_duplicate_uids_are_rejected(self) -> None:
        for value in (None, "", [], ["uid-one", ""], "uid-one,,uid-two", ["uid-one", "uid-one"]):
            with self.subTest(value=value):
                with self.assertRaises(AuthenticationConfigurationError):
                    _parse_authorized_uids(value)

    def test_timeout_defaults_to_fifteen_minutes(self) -> None:
        self.assertEqual(_parse_timeout(None), DEFAULT_SESSION_TIMEOUT_SECONDS)
        self.assertEqual(DEFAULT_SESSION_TIMEOUT_SECONDS, 900)

    def test_timeout_accepts_positive_integer(self) -> None:
        self.assertEqual(_parse_timeout(30), 30)
        self.assertEqual(_parse_timeout("900"), 900)

    def test_invalid_timeouts_are_rejected(self) -> None:
        for value in (True, 0, -1, 1.5, b"30", "1.5", ""):
            with self.subTest(value=value):
                with self.assertRaises(AuthenticationConfigurationError):
                    _parse_timeout(value)

    def test_missing_firebase_api_key_is_rejected_without_loading_private_files(self) -> None:
        with (
                patch(
                    "src.infrastructure.config.authentication_config.StreamlitSecretProvider",
                    return_value=object(),
                ),
                patch(
                    "src.infrastructure.config.authentication_config.EnvSecretProvider",
                    return_value=object(),
                ),
                patch(
                    "src.infrastructure.config.authentication_config.FallbackSecretProvider"
                ) as fallback_provider,
        ):
            fallback_provider.return_value.get_required.side_effect = RuntimeError(
                "missing"
            )
            with self.assertRaises(AuthenticationConfigurationError):
                load_authentication_config(project_root=Path("synthetic-root"))


class SessionLifecycleTests(unittest.TestCase):
    def test_session_has_absolute_expiry(self) -> None:
        session = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=900,
            now_utc=NOW,
        )
        self.assertEqual(session.created_at_utc, NOW)
        self.assertEqual(session.expires_at_utc, NOW + timedelta(seconds=900))

    def test_session_valid_before_but_not_at_expiration(self) -> None:
        session = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=30,
            now_utc=NOW,
        )
        allowlist = frozenset({AUTHORIZED_UID})
        self.assertTrue(
            is_session_valid(
                session,
                authorized_uids=allowlist,
                now_utc=session.expires_at_utc - timedelta(microseconds=1),
            )
        )
        self.assertFalse(
            is_session_valid(
                session,
                authorized_uids=allowlist,
                now_utc=session.expires_at_utc,
            )
        )

    def test_session_is_rejected_when_uid_removed_or_structure_malformed(self) -> None:
        session = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=900,
            now_utc=NOW,
        )
        self.assertFalse(
            is_session_valid(
                session,
                authorized_uids=frozenset(),
                now_utc=NOW,
            )
        )
        self.assertFalse(
            is_session_valid(
                {"firebase_uid": AUTHORIZED_UID},
                authorized_uids=frozenset({AUTHORIZED_UID}),
                now_utc=NOW,
            )
        )


class ProtectedExecutionBoundaryTests(unittest.TestCase):
    def test_authorized_protected_path_composes_existing_sensing_dashboard(self) -> None:
        infrastructure = object()
        app_container = object()
        page_dependencies = object()
        with (
                patch(
                    "src.gui.streamlit.app.get_infrastructure_container",
                    return_value=infrastructure,
                ),
                patch(
                    "src.main.compose_root_application.build_application_container",
                    return_value=app_container,
                ) as build_app,
                patch(
                    "src.main.streamlit_containers.compose_root_streamlit_sensing.build_sensing_page_dependencies",
                    return_value=page_dependencies,
                ) as build_page,
                patch("src.gui.streamlit.routing.router.render_router") as render_router,
        ):
            render_protected_application()

        build_app.assert_called_once_with(infrastructure)
        build_page.assert_called_once_with(app_container=app_container)
        render_router.assert_called_once_with(
            sensing_dependencies=page_dependencies,
        )

    def test_no_session_never_calls_protected_renderer(self) -> None:
        ui, calls = run_with(result=None)
        self.assertNotIn("protected", calls)
        self.assertIn("authentication", calls)

    def test_failed_authentication_never_calls_protected_renderer(self) -> None:
        _, calls = run_with(result=LoginResultStub(False, None))
        self.assertNotIn("protected", calls)

    def test_unauthorized_authenticated_identity_is_denied(self) -> None:
        ui, calls = run_with(
            result=LoginResultStub(True, IdentityStub("not-approved")),
        )
        self.assertNotIn("protected", calls)
        self.assertNotIn(AUTH_SESSION_KEY, ui.session_state)
        self.assertTrue(any("Access denied" in message for message in ui.errors))

    def test_authorized_login_creates_session_then_reruns_without_data_access(self) -> None:
        ui, calls = run_with(
            result=LoginResultStub(True, IdentityStub(AUTHORIZED_UID)),
        )
        self.assertNotIn("protected", calls)
        session = ui.session_state[AUTH_SESSION_KEY]
        self.assertIsInstance(session, AuthenticatedSession)
        self.assertEqual(session.expires_at_utc, NOW + timedelta(seconds=900))

    def test_valid_session_reaches_protected_renderer(self) -> None:
        ui = StreamlitStub()
        ui.session_state[AUTH_SESSION_KEY] = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=900,
            now_utc=NOW,
        )
        _, calls = run_with(streamlit_api=ui)
        self.assertEqual(calls, ["protected"])

    def test_expired_session_is_cleared_before_protected_renderer(self) -> None:
        ui = StreamlitStub()
        session = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=30,
            now_utc=NOW,
        )
        ui.session_state[AUTH_SESSION_KEY] = session
        _, calls = run_with(streamlit_api=ui, now=session.expires_at_utc)
        self.assertNotIn("protected", calls)
        self.assertNotIn(AUTH_SESSION_KEY, ui.session_state)
        self.assertTrue(any("expired" in message for message in ui.infos))

    def test_malformed_stored_session_is_cleared_before_protected_renderer(self) -> None:
        ui = StreamlitStub()
        ui.session_state[AUTH_SESSION_KEY] = {
            "firebase_uid": AUTHORIZED_UID,
            "email": "admin@example.test",
        }
        _, calls = run_with(streamlit_api=ui)
        self.assertNotIn("protected", calls)
        self.assertNotIn(AUTH_SESSION_KEY, ui.session_state)

    def test_removed_uid_invalidates_session_before_protected_renderer(self) -> None:
        ui = StreamlitStub()
        ui.session_state[AUTH_SESSION_KEY] = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=900,
            now_utc=NOW,
        )

        def updated_config():
            return AuthenticationConfig(
                firebase_api_key="synthetic-api-key",
                authorized_firebase_uids=frozenset(),
                session_timeout_seconds=900,
            )

        _, calls = run_with(streamlit_api=ui, config=updated_config)
        self.assertNotIn("protected", calls)
        self.assertNotIn(AUTH_SESSION_KEY, ui.session_state)

    def test_logout_clears_session_before_protected_renderer(self) -> None:
        ui = StreamlitStub(logout=True)
        ui.session_state[AUTH_SESSION_KEY] = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=900,
            now_utc=NOW,
        )
        ui.session_state["sensing_selected_tenant_name"] = "Synthetic"
        ui.session_state["session_context"] = object()
        ui.session_state["auth_pwd"] = "synthetic-password"
        _, calls = run_with(streamlit_api=ui)
        self.assertNotIn("protected", calls)
        self.assertNotIn(AUTH_SESSION_KEY, ui.session_state)
        self.assertNotIn("sensing_selected_tenant_name", ui.session_state)
        self.assertNotIn("session_context", ui.session_state)
        self.assertNotIn("auth_pwd", ui.session_state)

    def test_invalid_configuration_never_builds_auth_or_protected_services(self) -> None:
        def invalid_config():
            raise AuthenticationConfigurationError("invalid")

        ui, calls = run_with(config=invalid_config)
        self.assertEqual(calls, [])
        self.assertTrue(any("configuration is invalid" in msg for msg in ui.errors))

    def test_session_validation_does_not_extend_deadline(self) -> None:
        ui = StreamlitStub()
        original = create_authenticated_session(
            firebase_uid=AUTHORIZED_UID,
            email="admin@example.test",
            session_timeout_seconds=900,
            now_utc=NOW,
        )
        ui.session_state[AUTH_SESSION_KEY] = original
        run_with(streamlit_api=ui, now=NOW + timedelta(seconds=20))
        self.assertIs(ui.session_state[AUTH_SESSION_KEY], original)
        self.assertEqual(original.expires_at_utc, NOW + timedelta(seconds=900))


if __name__ == "__main__":
    unittest.main()
