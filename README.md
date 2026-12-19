# Device Connectivity Status

Internal, read-only Streamlit dashboard for an approved Platform Administrator.

## Install and run

Use Python 3.12.10, the verified runtime. Create the verification environment and install the hash-locked dependencies from the repository root:

```powershell
python -m venv .venv-verification
.\.venv-verification\Scripts\python.exe -m pip install --require-hashes -r requirements.lock.txt
.\.venv-verification\Scripts\python.exe -m streamlit run src/gui/streamlit/app.py
```

Direct runtime dependencies are declared in `pyproject.toml`; `requirements.txt` installs the local project from that metadata. `requirements.lock.txt` is the Windows AMD64 / CPython 3.12.10 lock generated from those declarations. It pins exact resolved versions and artifact SHA-256 hashes. The `auth-firebase` 0.1.0 wheel remains pinned by its release URL and SHA-256. Other operating systems are not covered by this lock.

Run the offline tests with:

```powershell
.\.venv-verification\Scripts\python.exe -B -m unittest discover -s tests -v
```

## Trusted configuration

Configure values through Streamlit server secrets or the ignored local `.env` file. Do not commit real values.

Example `.streamlit/secrets.toml` using placeholders:

```toml
FIREBASE_API_KEY = "<firebase-api-key>"
AUTHORIZED_FIREBASE_UIDS = ["<approved-platform-administrator-uid>"]
SESSION_TIMEOUT_SECONDS = 900
```

Equivalent ignored `.env` entries are:

```dotenv
FIREBASE_API_KEY=<firebase-api-key>
AUTHORIZED_FIREBASE_UIDS=<uid-one>,<uid-two>
SESSION_TIMEOUT_SECONDS=900
```

The UID allowlist is trusted server-side configuration. Missing, empty, duplicate, or malformed UIDs fail closed. The default session duration is 900 seconds; configured durations must be positive integers.

The Firebase package authenticates email and password and returns the Firebase UID and email. This application separately authorizes the UID by exact, case-sensitive allowlist match. Email, customer selection, profile data, and generic membership or role records do not grant access. The customer selector is an operational filter for an authorized administrator.

## Session and security behavior

The application creates a session only after successful Firebase authentication and UID authorization. Expiration is absolute and checked on each Streamlit execution; ordinary widget reruns do not extend it. An idle browser may continue to show already-rendered content until its next execution or refresh.

Logout clears this application's session and protected widget state. It does not revoke Firebase tokens or sign the user out of other applications. The authentication package does not return Firebase ID tokens, so the application does not continuously validate Firebase account disablement or token revocation. Restart Streamlit after changing trusted configuration to ensure the process observes the updated values.

Automated security tests use synthetic identities and do not contact Firebase, Google Sheets, RTDB, or AWS AppSync.
