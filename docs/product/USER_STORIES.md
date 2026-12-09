# User Stories – Battery Fleet Monitor MVP

Each story follows *As a … I want … so that …*, is linked to requirements
([requirements.json](../requirements.json)) and has executable acceptance criteria in
[`features/`](../../features). Personas come from the [product brief](PRODUCT_BRIEF.md).

| ID | User story | Requirements | Acceptance criteria | Automated by | Status |
|---|---|---|---|---|---|
| US-01 | As **Lena** (test engineer), I want to log in with my account, so that only authorised people can see and change fleet data. | REQ-004, REQ-008 | [login.feature](../../features/login.feature) | `tests/ui/test_login_ui.py`, `tests/api/test_auth_api.py` | ✅ Done |
| US-02 | As **Markus** (fleet manager), I want to see every battery with its SoH and a status (OK / WARNING / CRITICAL), so that I know which batteries need action. | REQ-001, REQ-002 | [soh_status.feature](../../features/soh_status.feature) | `tests/unit/`, `tests/ui/test_fleet_ui.py` | ✅ Done |
| US-03 | As **Markus**, I want to filter the fleet by status, so that I can focus on critical batteries first. | REQ-007 | [fleet_filter.feature](../../features/fleet_filter.feature) | `tests/ui/test_fleet_ui.py`, `tests/api/test_batteries_api.py` | ✅ Done |
| US-04 | As **Lena**, I want to record a new capacity measurement and see the new SoH immediately, so that the fleet status is always current. | REQ-001, REQ-002, REQ-009 | [measurement.feature](../../features/measurement.feature) | `tests/ui/test_fleet_ui.py`, `tests/api/test_batteries_api.py` | ✅ Done |
| US-05 | As **Lena**, I want implausible values to be rejected with a clear message, so that typos do not create false alarms. | REQ-003 | [measurement.feature](../../features/measurement.feature) | `tests/unit/`, `tests/api/`, `tests/ui/` | ✅ Done |
| US-06 | As **Markus** (viewer), I want read-only access, so that I cannot change lab data by mistake. | REQ-005 | [access_control.feature](../../features/access_control.feature) | `tests/api/test_auth_api.py`, `tests/ui/test_fleet_ui.py` | ✅ Done |
| US-07 | As an **integration developer**, I want a stable JSON API with clear error codes, so that other tools can use the fleet data. | REQ-004, REQ-006, REQ-010 | [api_contract.feature](../../features/api_contract.feature) | `tests/api/` | ✅ Done |
| US-08 | As **Markus**, I want to see the measurement history of a battery, so that I can see how fast it degrades. | REQ-011 | [measurement_history.feature](../../features/measurement_history.feature) | `tests/api/test_history_api.py`, `tests/ui/test_history_ui.py` (written first – TDD) | ✅ Done (QA-4) |

## Prioritisation (MoSCoW)

| Must | Should | Could | Won't (this release) |
|---|---|---|---|
| US-01 … US-07 (MVP), US-08 | Configurable SoH thresholds | Export to CSV | Live BMS / CAN data, e-mail alerts |

## How acceptance criteria connect to tests

1. Every scenario in `features/*.feature` carries the requirement tag (for example `@REQ-002`).
2. Every automated test carries the same ID: `@pytest.mark.req("REQ-002")`.
3. After each run the [traceability matrix](../../README.md#requirements-coverage) shows
   requirement → number of tests → result, so a reviewer can follow
   **story → acceptance criterion → test → result**.
