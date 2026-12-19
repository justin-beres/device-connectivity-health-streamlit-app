# Repository guidance

## Purpose and boundaries

- This repository contains Device Connectivity Health, an internal Streamlit application for an authorized Platform Administrator. The existing screen title is “Device Connectivity Status.”
- Treat application behavior, authentication, authorization, session management, dependency declarations, and runtime configuration as established contracts unless a task explicitly authorizes changes.
- Do not use production customer information, credentials, administrator UIDs, tokens, or private configuration in documentation, tests, examples, or logs. Use placeholders and synthetic test data.
- Do not access external services or launch the production-connected application unless the task explicitly authorizes it and the operation is safe.

## Architecture and evidence

- Follow the existing separation among Streamlit presentation, application use cases and ports, domain policies/entities, infrastructure adapters, and composition roots. Do not add layers or move modules solely for symmetry.
- Keep the authentication guard ahead of protected infrastructure construction and customer-data retrieval.
- When documenting behavior, cite the implementation or configuration and distinguish implemented, partially implemented, inferred, and unknown behavior. Do not claim a production deployment without evidence.
- Keep customer selection described as an operational filter for an authorized administrator, not an authorization control.

## Local verification

- The documented verification target is Windows AMD64 with CPython 3.12.10. Use the repository lock for that target only.
- Offline tests: `.venv-verification\Scripts\python.exe -B -m unittest discover -s tests -v`.
- Application launch: `.venv-verification\Scripts\python.exe -m streamlit run src/gui/streamlit/app.py`. This can connect to configured external services after authorization; do not run it as an offline test.
- Keep local environments, secrets, and credentials out of version control. Review `git status` and the full diff before any staging or commit operation.

## Documentation

- Keep README concise and link to the focused guides in `docs/`.
- Store approved PlantUML sources and rendered SVGs together under `docs/diagrams/`; keep diagrams evidence-based and label unverified environments.
- Preserve existing documentation and image resources unless an authorized task explicitly changes them.
