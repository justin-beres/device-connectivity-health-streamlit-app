# Architecture

## Purpose and evidence

This guide describes the implemented Device Connectivity Health application at repository revision `95e014c577ceb7f3efe28ea4d44bd8784dcdd278`. It is based on static source and configuration inspection. The owner separately confirmed successful use of the accepted application; this guide’s inspection did not launch it. Status labels distinguish implemented behavior from configured but unverified or unknown behavior.

## Runtime boundary

`src/gui/streamlit/app.py` is the Streamlit entry point. It configures the page, loads trusted authentication settings, validates any current application session, renders the `auth-firebase` login form when needed, checks the authenticated UID against the allowlist, creates an authorized session, and processes logout. Only after those checks does it call `render_protected_application()`.

The protected renderer lazily imports and calls the application and Streamlit composition roots. The cached `get_infrastructure_container()` is invoked from this protected path, so protected infrastructure construction and its data access are behind the guard. The cache is a shared Streamlit resource for infrastructure; authenticated identity and authorization state are kept in the browser session, not in this resource cache.

## Components and dependency flow

| Boundary | Implemented responsibility | Evidence |
|---|---|---|
| Streamlit presentation | Entry guard, session-state adapter, sensing view and rendering | `src/gui/streamlit/app.py`; `src/gui/streamlit/session/authenticated_session_adapter.py`; `src/gui/streamlit/screens/sensing/` |
| Domain | Exact administrator UID policy and authenticated-session value | `src/domain/security/administrator_authorization.py`; `src/domain/security/authenticated_session.py` |
| Application | Session policy, sensing administration and live-status use cases; ports for external access | `src/application/security/session_policy.py`; `src/application/use_cases/sensing/`; `src/application/ports/` |
| Interface adapters | Presenter and view models transform use-case results for Streamlit | `src/interface_adapters/presenters/sensing/`; `src/interface_adapters/view_models/sensing/` |
| Composition | Application and infrastructure dependency construction | `src/main/compose_root_application.py`; `src/main/compose_root_infrastructure.py`; `src/main/streamlit_containers/` |
| Infrastructure | Firebase RTDB, Google Sheets and AWS AppSync access | `src/infrastructure/persistence/`; `src/main/infrastructure_containers/` |
| Authentication dependency | Firebase email/password identity through the released package | `auth-firebase` 0.1.0 reference in `pyproject.toml`; public imports in `src/gui/streamlit/app.py` |

Application use cases receive ports; the infrastructure composition root supplies adapters. The Streamlit entry point directly coordinates authentication configuration, domain authorization/session policy, and the GUI session adapter. This is the observed implementation boundary; the diagram does not imply every dependency is mediated by a port.

## Connectivity data flow

After authorization, the application composition root builds tenant/device administration and sensor live-status use cases. The sensing administration use case loads tenant profiles, applies its existing tenant-name exclusion rule, sorts choices, resolves the selected tenant, retrieves device profiles, and supplies sensor identifiers to the live-status use case. For each sensor, the live-status use case obtains connectivity status through the AppSync port and the latest sensor event through the sensor-event repository. The presenter derives summary counts and detail view models; the Streamlit renderer displays the customer selector, metrics, and sensor, gateway, and offline-sensor tabs.

The detailed flow is shown in [the connectivity monitoring activity diagram](diagrams/connectivity-monitoring.svg) ([editable source](diagrams/connectivity-monitoring.puml)). The diagram abstracts individual fields and does not restate connectivity thresholds; the application’s existing returned status is used.

## Authentication and protected execution

Firebase authentication establishes identity. Application policy separately authorizes the returned UID using trusted configuration. The application-owned session has an absolute expiry, is validated on each Streamlit execution, and is cleared on logout or invalidation. Infrastructure construction and customer data retrieval follow the successful guard. See [Security](security.md) and [the authentication/session sequence](diagrams/authentication-session.svg) ([source](diagrams/authentication-session.puml)).

## Runtime and deployment evidence

**Verified/owner-confirmed:** local Windows AMD64, CPython 3.12.10, Streamlit 1.68.0 and the accepted dependency selection. The fresh Windows lock installation and offline tests were reported successful by the owner.

**Configured, not verified:** `.devcontainer/devcontainer.json` names a Python 3.12 Bookworm development container and specifies installation and Streamlit commands. The container has not been executed in this documentation task.

**Unknown:** production hosting, production network topology, deployed replicas, managed identity configuration, and production ingress are not established by repository evidence. The [deployment diagram](diagrams/deployment.svg) ([source](diagrams/deployment.puml)) therefore shows only the verified local context, configured-but-unverified container, and evidenced external services; it does not claim a production deployment.

## Design and operational limits

- `src/gui/streamlit/screens/sensing/main_sensing_renderer.py` currently displays a fixed timestamp string. It should not be interpreted as a live source freshness measurement.
- The composition root requests the Google Sheets `spreadsheets` read/write OAuth scope (`src/main/infrastructure_containers/utils_sheets_composition_root.py` and `src/infrastructure/auth/google_sheets/google_api_scopes.py`). This is the configured scope; effective permissions were not verified against Google.
- The source includes Firebase RTDB, Google Sheets, and AWS AppSync adapters. Their production availability and service-side permissions were not tested here.
- The documented Python lock targets Windows AMD64 / CPython 3.12.10 only.

## Diagrams

| Diagram | Question answered |
|---|---|
| [Deployment](diagrams/deployment.svg) · [source](diagrams/deployment.puml) | Which local/configured runtime contexts and external services are evidenced? |
| [Components](diagrams/components.svg) · [source](diagrams/components.puml) | Which active components own security, use cases, composition, adapters, and presentation? |
| [Authentication and session](diagrams/authentication-session.svg) · [source](diagrams/authentication-session.puml) | How does identity become an authorized session, and where is protected execution blocked? |
| [Connectivity monitoring](diagrams/connectivity-monitoring.svg) · [source](diagrams/connectivity-monitoring.puml) | How does selected-customer data become dashboard metrics and details? |
