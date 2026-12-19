# Device Connectivity Health

Device Connectivity Health is an internal, read-only Streamlit dashboard for an explicitly authorized Platform Administrator. The implemented dashboard screen keeps the title **Device Connectivity Status**. It supports cross-customer operational filtering and displays sensor and gateway connectivity summaries and device details.

## Quick start

The verified installation target is Windows AMD64 with CPython 3.12.10. From the repository root:

```powershell
python -m venv .venv-verification
.\.venv-verification\Scripts\python.exe -m pip install --require-hashes -r requirements.lock.txt
.\.venv-verification\Scripts\python.exe -m streamlit run src/gui/streamlit/app.py
```

The application normally opens at `http://localhost:8501`. Run the offline regression suite with:

```powershell
.\.venv-verification\Scripts\python.exe -B -m unittest discover -s tests -v
```

`pyproject.toml` declares eight direct dependencies. `requirements.txt` installs the project from that metadata. `requirements.lock.txt` pins 68 distributions with hashes for Windows AMD64 and CPython 3.12.10; this lock has not been verified for other operating systems. It includes the released `auth-firebase` 0.1.0 wheel. The development container is configured for Python 3.12 but has not been executed or verified.

## Trusted configuration

Provide trusted server-side settings through Streamlit secrets or the ignored local `.env` file. Example values below are placeholders only:

```toml
FIREBASE_API_KEY = "<firebase-api-key>"
AUTHORIZED_FIREBASE_UIDS = ["<approved-platform-administrator-uid>"]
SESSION_TIMEOUT_SECONDS = 900
```

See the [application runbook](docs/runbook.md) for setup steps and [security documentation](docs/security.md) for authorization and session behavior. Do not commit credentials or real administrator identifiers.

## Documentation

- [Architecture](docs/architecture.md)
- [Runbook](docs/runbook.md)
- [Security](docs/security.md)
- [Repository audit](docs/repository-audit.md)
- [Repository contributor and agent instructions](AGENTS.md)

## Evidence and limitations

The source, dependency declarations, and configuration establish the documented design. The accepted Windows environment installation, 25 offline test passes, and owner smoke tests are owner-confirmed results; they were not repeated as part of this documentation-only task. Production hosting details are not established by this repository. Session expiry is checked on Streamlit executions; already-rendered content can remain visible in an idle browser until another execution. See [Security](docs/security.md) for the full limits.
