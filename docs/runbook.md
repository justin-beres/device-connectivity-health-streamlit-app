# Application runbook

## Scope and status

This runbook covers local operation of Device Connectivity Health. It does not describe a production deployment, which is not established in this repository. Installation and testing results below are owner-confirmed results for Windows AMD64 and CPython 3.12.10; commands are documented from the repository configuration and have not been rerun during this documentation task.

## Prerequisites

- Windows AMD64 and CPython 3.12.10 for the verified lock.
- Network and trusted service configuration needed for Firebase Authentication, Firebase RTDB, Google Sheets, and AWS AppSync when the protected dashboard runs.
- Trusted application configuration described below.

The repository declares eight direct dependencies in `pyproject.toml`. `requirements.txt` installs the project from that metadata. `requirements.lock.txt` locks 68 distributions with hashes for the Windows/Python target only. It includes `auth-firebase` 0.1.0 as a pinned wheel. The configured Python 3.12 development container is not verified.

## Configure trusted settings

Supply settings through Streamlit server secrets or a local ignored `.env`. Do not put actual values in source control. For `.streamlit/secrets.toml`, use placeholders while preparing the file:

```toml
FIREBASE_API_KEY = "<firebase-api-key>"
AUTHORIZED_FIREBASE_UIDS = ["<approved-platform-administrator-uid>"]
SESSION_TIMEOUT_SECONDS = 900
```

Equivalent `.env` values are `FIREBASE_API_KEY=<firebase-api-key>`, `AUTHORIZED_FIREBASE_UIDS=<uid-one>,<uid-two>`, and `SESSION_TIMEOUT_SECONDS=900`. Values must come from trusted server-side configuration. The UID allowlist must be nonempty and valid; session duration must be a positive integer. The default duration is 900 seconds. The app’s configuration source may be cached by Streamlit; restart the process after changing trusted settings so the application observes them.

Never print or commit credentials, allowlist values, service-account information, or customer data. See [Security](security.md) for access policy and limitations.

## Install and launch

From the repository root in PowerShell:

```powershell
python -m venv .venv-verification
.\.venv-verification\Scripts\python.exe -m pip install --require-hashes -r requirements.lock.txt
.\.venv-verification\Scripts\python.exe -m pip check
.\.venv-verification\Scripts\python.exe -m streamlit run src/gui/streamlit/app.py
```

The default local address is `http://localhost:8501`. Authenticate with the approved administrator account. After authorization, the app initializes protected services and renders the dashboard. Customer selection is an operational filter; selecting a customer causes Streamlit to execute the page again. Use **Log out** in the sidebar to clear this app’s session and return to login.

Stop the local Streamlit process with `Ctrl+C` in the terminal that is running it. This is standard local process control; it does not revoke Firebase tokens.

## Offline tests

Run the offline unit tests with:

```powershell
.\.venv-verification\Scripts\python.exe -B -m unittest discover -s tests -v
```

The accepted baseline is 25 passing offline tests, as reported by the owner. They use synthetic data and do not contact Firebase, Google Sheets, RTDB, or AWS AppSync. This report did not rerun them.

## Troubleshooting

- **Invalid authentication configuration:** check that the trusted Firebase API key, nonempty administrator UID allowlist, and positive session timeout are present in the server configuration. Do not paste values into logs or support requests.
- **Access denied after sign-in:** verify the authenticated Firebase UID is present exactly in the trusted allowlist. Email or customer selection does not grant access.
- **Expired session:** sign in again. The expiry is absolute; normal widget interactions do not extend it.
- **Configuration changes not observed:** restart the Streamlit process.
- **Service or data errors after authorization:** verify service availability and credentials through the approved operations process. This runbook does not prescribe changes to external permissions or production systems.
- **Development container:** the repo config specifies Python 3.12 Bookworm, but this context has not been run or verified; use the Windows lock only for its documented target.

## Owner-confirmed operational baseline

The owner reported successful fresh-environment installation, `pip check`, 25 offline regression tests, and smoke tests. These are accepted prior results, not checks repeated during documentation generation. Production hosting and operations remain undocumented because the repository does not establish them.
