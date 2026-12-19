# Security model and limitations

## Intended use and evidence

Device Connectivity Health is an internal, read-only operational dashboard for explicitly approved Platform Administrators. It intentionally supports cross-customer visibility. Customer selection filters the displayed data; it is not an authorization boundary.

This guide describes the implemented source at the accepted checkpoint. The security flow was inspected statically; no live authentication, service access, or production permission verification occurred during documentation generation.

## Identity and authorization

The released `auth-firebase` 0.1.0 dependency authenticates email/password credentials and returns the authenticated Firebase UID and email. `src/gui/streamlit/app.py` separately applies the application’s administrator authorization policy. The trusted `AUTHORIZED_FIREBASE_UIDS` setting is parsed by `src/infrastructure/config/authentication_config.py` and checked by `src/domain/security/administrator_authorization.py` using exact, case-sensitive UID matching. Email, profile data, membership, generic role data, URL parameters, and customer selection do not authorize access.

Missing, empty, or malformed authorization configuration fails closed. A successful Firebase login without an allowed UID does not create the application session and does not reach the protected renderer. Do not place actual UID values in documentation, source control, browser input, or logs. Provide the allowlist only through trusted server-side settings.

## Protected execution boundary

On each Streamlit execution, the entry point loads trusted configuration, retrieves and validates the application session, checks expiry and current UID authorization, and processes logout. If there is no valid authorized session, the login/denial path stops before the protected renderer. The protected renderer then constructs the application and infrastructure dependencies and loads customer/device information. Its cached infrastructure factory is called only after the guard.

The source trace is `src/gui/streamlit/app.py` (`run_application`, `render_protected_application`, and `get_infrastructure_container`), supported by `src/application/security/session_policy.py` and the session adapter. The [sequence diagram](diagrams/authentication-session.svg) shows the guarded paths.

## Session lifecycle and logout

The application stores an authenticated session in the current Streamlit session state. The session is created only after authentication and administrator authorization succeed. It has an absolute UTC expiry, defaulting to 900 seconds. Every application execution checks it; ordinary widget reruns do not extend the deadline. Updated allowlist configuration is applied when observed by the application.

Logout clears this application’s session and protected session-state data, then reruns to show login. It does not revoke Firebase tokens or sign the user out of other applications. No Firebase ID token is retained for continuous revocation checks.

Session expiry is execution-based, not an idle-browser timer. Already-rendered content may remain visible in an idle browser until a refresh or other Streamlit execution. Session expiry must not be described as Firebase token revocation or account-disablement enforcement.

## External data access and permissions

Protected data sources are initialized after the authorization guard: Firebase Realtime Database, Google Sheets, and AWS AppSync. Their service-side configuration and effective permissions were not tested in this documentation task.

Static inspection confirms that `src/main/infrastructure_containers/utils_sheets_composition_root.py` passes `SHEETS_SCOPES_READ_WRITE` from `src/infrastructure/auth/google_sheets/google_api_scopes.py` to the Google service-account credentials provider. This requests the Sheets read/write OAuth scope. The app’s intended dashboard behavior is read-only, but this configuration is broader than read-only at the OAuth scope level. Whether the credential has effective access and whether other service-side controls constrain it are **Unknown** from static source inspection. No permission scope was changed.

The application uses an administrator allowlist for application access, while actual access to remote data also depends on the configured service credentials and external service permissions. No expansion or production permission change is documented here.

## Trusted configuration

The logical settings are `FIREBASE_API_KEY`, `AUTHORIZED_FIREBASE_UIDS`, and `SESSION_TIMEOUT_SECONDS`. Keep values in trusted Streamlit secrets or ignored local configuration. Do not commit `.env`, `.streamlit/secrets.toml`, service-account credentials, actual administrator identifiers, or tokens. The [runbook](runbook.md) provides placeholder-only setup examples.

## Known limitations

- The authentication package does not return Firebase ID tokens to the application; continuous Firebase account-disablement and token-revocation checks are not implemented.
- An idle browser can retain already-rendered dashboard information until its next execution.
- Google Sheets is configured with a read/write scope even though the dashboard is intended to be read-only; effective permissions were not independently verified.
- Production hosting, ingress, monitoring, and production service permissions are not established by this repository.
