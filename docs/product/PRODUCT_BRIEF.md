# Product Brief – Battery Fleet Monitor

> Portfolio product. The company context is fictional; the product, requirements
> and tests in this repository are real and runnable.

## 1. Vision

**Battery Fleet Monitor helps battery test labs and fleet operators see at a glance
which cells are degrading, so that a critical battery is never found too late.**

## 2. Problem

Battery test labs and operators of stationary storage or e-mobility fleets measure
capacity regularly, but the results often end up in spreadsheets:

- State of Health (SoH) is calculated by hand → calculation and copy errors.
- Nobody sees the whole fleet at once → a battery below 70 % SoH can stay in use for weeks.
- Implausible values (typos, faulty measurements) are not caught at entry.
- Anyone with the file can change the data → no clear responsibility.

## 3. Target users (personas)

| Persona | Role | Goal | Pain today | Product role |
|---|---|---|---|---|
| **Lena** – Battery test engineer | Runs capacity tests in the lab | Record measurements quickly and correctly | Manual SoH calculation, typos | `editor` |
| **Markus** – Fleet / maintenance manager | Plans replacements and budget | See which batteries need action | No overview, finds problems late | `viewer` |
| **Deniz** – QA engineer | Owns product quality | Release with confidence | Manual regression, no traceability | (test team) |

## 4. Value proposition

| For Lena | For Markus | For the organisation |
|---|---|---|
| SoH is calculated automatically, implausible values are rejected | One dashboard with OK / WARNING / CRITICAL and filters | Fewer late detections, clear roles, auditable quality |

## 5. Scope

**MVP (v0.1) – in scope**

| Feature | Requirements |
|---|---|
| Automatic SoH calculation | REQ-001 |
| Status thresholds OK ≥ 80 %, WARNING 70–79.9 %, CRITICAL < 70 % | REQ-002 |
| Plausibility check of measurements (> 0 and ≤ 120 % of nominal) | REQ-003 |
| Login and role-based access (editor / viewer) | REQ-004, REQ-005, REQ-008 |
| Fleet dashboard with status filter | REQ-007 |
| Record a measurement, status updates immediately | REQ-009 |
| REST API with a stable JSON contract | REQ-006, REQ-010 |

**Out of scope for the MVP**

- Live data from a BMS or CAN bus (planned later, see the embedded projects)
- SoH estimation from internal resistance or impedance
- Email / push alerts
- Multi-site and multi-tenant support

## 6. Assumptions

- Capacity is measured in the lab with a standard procedure; the app only stores the result.
- Nominal capacity comes from the cell datasheet and does not change.
- SoH thresholds (80 % / 70 %) follow common end-of-life practice and can be made configurable later.

## 7. Risks and how we handle them

| Risk | Impact | Mitigation |
|---|---|---|
| Wrong SoH due to calculation errors | Wrong replacement decisions | Unit tests with boundary values on every commit (already found one bug) |
| Wrong data entered | False alarms or missed CRITICAL cells | Plausibility check in UI and API (REQ-003) |
| Unauthorised changes | Loss of trust in data | Role model, 401/403 tests (REQ-004, REQ-005) |
| API changes break integrations | Downstream tools fail | JSON Schema contract tests (REQ-006) |
| Slow regression testing | Slow releases | Automated unit, API and UI suites in CI |

## 8. Stakeholders

| Stakeholder | Interest | Involvement |
|---|---|---|
| Lab team (Lena) | Fast, correct data entry | Story reviews, user acceptance |
| Fleet management (Markus) | Reliable overview | Sets priorities, accepts releases |
| QA (Deniz) | Release quality | Test strategy, KPIs, release decision support |
| Development | Clear requirements | Sprint planning, code reviews |

## 9. How we will measure success

Detailed KPIs follow on day 4. First candidates:

- **Time to detect** a battery that drops to CRITICAL (from measurement to visible status)
- **Rejected implausible entries** per month (data quality)
- **Requirement coverage** by automated tests (target: 100 % of MVP requirements)
- **Escaped defects** found after release
