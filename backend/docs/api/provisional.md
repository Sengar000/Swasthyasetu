# Phases 4 and 5 · Provisional inventory

[Overview](README.md) · [Shared rules](standards.md) · [Scope](authentication.md) · [Database](../database-design.md)

All operations require an authenticated facility context. Writes require CSRF, operation protection and version checks where mutable. POST sync batches use device-scoped operation IDs. React handles staff administration and operations. Flutter handles permitted patient reads, assistance and sync. Keep queue counters, rule administration and audit writes internal.

| Phase | Method | Route | Workflow | Authorization and limits |
|---|---|---|---|---|
| 4 | GET | `/api/v1/facilities/{facility_id}/availability/` | Doctor availability | D own or FA write, authorized users read. Check intervals across facilities. |
| 4 | POST | `/api/v1/facilities/{facility_id}/availability/` | Doctor availability | D own or FA write, authorized users read. Check intervals across facilities. |
| 4 | PATCH | `/api/v1/availability/{availability_id}/` | Availability edit | D own or FA. Require version. |
| 4 | GET | `/api/v1/encounters/` | Visit list | P own or authorized facility staff. Filter by status. |
| 4 | POST | `/api/v1/encounters/{encounter_id}/consultations/` | Start or supersede consultation | D only. Corrections reference supersedes_id. |
| 4 | GET | `/api/v1/consultations/{consultation_id}/` | Consultation detail | D writes in progress only. P limited read. |
| 4 | PATCH | `/api/v1/consultations/{consultation_id}/` | Consultation detail | D writes in progress only. P limited read. |
| 4 | POST | `/api/v1/consultations/{consultation_id}/finalize/` | Finalize | D records end time, freeze notes. |
| 4 | GET | `/api/v1/queues/entries/` | Queue | R D authorized FA. Server assigns official token atomically to eligible accepted encounter. |
| 4 | POST | `/api/v1/queues/entries/` | Queue | R D authorized FA. Server assigns official token atomically to eligible accepted encounter. |
| 4 | GET | `/api/v1/queues/entries/{entry_id}/` | Token status | P own or staff. Calculate position, never renumber. |
| 4 | POST | `/api/v1/queues/next/` | Call next | R D. Lock eligible waiting row ordered by priority, arrival, token. |
| 4 | POST | `/api/v1/queues/entries/{entry_id}/transitions/` | Queue state | R D. Validate state, version and clinician decisions. |
| 4 | GET | `/api/v1/referrals/` | Referral list and send | P own limited read, authorized staff read, D creates with source encounter and sharing authority. |
| 4 | POST | `/api/v1/referrals/` | Referral list and send | P own limited read, authorized staff read, D creates with source encounter and sharing authority. |
| 4 | GET | `/api/v1/referrals/{referral_id}/` | Handoff | Authorized parties. Minimum necessary information only. |
| 4 | POST | `/api/v1/referrals/{referral_id}/transitions/` | Referral state | Authorized source or destination staff. Verify local identity before linking receiving encounter. |
| 4 | GET | `/api/v1/alerts/` | Emergency alerts | R D FA read. Supervised A, R or D may create unlinked MANUAL_EMERGENCY. Deduplicate. |
| 4 | POST | `/api/v1/alerts/` | Emergency alerts | R D FA read. Supervised A, R or D may create unlinked MANUAL_EMERGENCY. Deduplicate. |
| 4 | POST | `/api/v1/alerts/{alert_id}/transitions/` | Alert state | Authorized responders acknowledge or resolve with actor and time. |
| 4 | POST | `/api/v1/consultations/{consultation_id}/follow-ups/` | Schedule follow-up | D. Verify contact permission before outreach. |
| 5 | GET | `/api/v1/inventory/medicines/` | Medicines | Authorized catalogue users. |
| 5 | GET | `/api/v1/inventory/stock/` | Stock | PH or authorized FA create batch. D, PH, FA and P limited availability read. |
| 5 | POST | `/api/v1/inventory/stock/` | Stock | PH or authorized FA create batch. D, PH, FA and P limited availability read. |
| 5 | PATCH | `/api/v1/inventory/stock/{stock_id}/` | Verify stock | PH or authorized FA. Compare version, batch, quantity, expiry and verification time. |
| 5 | GET | `/api/v1/service-areas/` | Areas | A assigned or FA. |
| 5 | GET | `/api/v1/asha/assignments/` | Assignments | A own read. FA manages. |
| 5 | POST | `/api/v1/asha/assignments/` | Assignments | A own read. FA manages. |
| 5 | GET | `/api/v1/asha/patients/` | Patient working list | A active cases and areas only. |
| 5 | GET | `/api/v1/complaints/` | Grievances | P own, assigned A assisted submission, grievance handlers, C scoped reads. |
| 5 | POST | `/api/v1/complaints/` | Grievances | P own, assigned A assisted submission, grievance handlers, C scoped reads. |
| 5 | GET | `/api/v1/complaints/{complaint_id}/` | Complaint detail | Permitted parties only. Limit event visibility. |
| 5 | POST | `/api/v1/complaints/{complaint_id}/events/` | Complaint state | Grievance handlers and C. Update current state and append event together. |
| 5 | POST | `/api/v1/sync/devices/` | Device registration | Authorized Flutter user. Bind installation, user and facility. |
| 5 | POST | `/api/v1/sync/operations/` | Outbox | Authenticated registered device. Per-operation receipts. |
| 5 | GET | `/api/v1/sync/working-set/` | Refresh | Registered device. Current authorized set only. |
| 5 | POST | `/api/v1/sync/operations/{operation_id}/review/` | Review | Authorized reviewer. Require device context to disambiguate operation ID. |
| 5 | GET | `/api/v1/follow-ups/` | Due visits | P own, assigned A or D. |
| 5 | POST | `/api/v1/follow-ups/{follow_up_id}/transitions/` | Follow-up state | Assigned A or D. Check completion patient. |
| 5 | GET | `/api/v1/analytics/facility-summary/` | Facility report | FA or authorized D. Aggregate by bounded date range. |
| 5 | GET | `/api/v1/analytics/cmo-summary/` | CMO report | C assigned facilities only. Review small-group suppression. |

## Operational rules

Allocate tokens per facility, local date and queue with a transactional counter upsert and one active entry per encounter. Never admit a provisional encounter or permit client tokens. Manual review remains available without AI. Use existing facility listing with an explicitly approved referral-destination projection before enabling handoff. Source consent and staff identity checks precede disclosure. No source chart access. Emergency assistance is independent of alerts. Follow-up completion requires an encounter for the same patient. Stock freshness defaults to a provisional 24 hours. Stale, expired or unknown-expiry batches cannot imply availability. Reports use PostgreSQL aggregates only.

## Offline protocol

Register installation_id, platform and optional app_version. Send device_id and up to 20 operations in dependency order. Each carries operation_id, entity_type, entity_id, operation_type, base_version when editing, client_created_at and structured data. Reject arbitrary model names, unsupported operations and server-controlled fields. Persist only the keyed fingerprint and result metadata in SyncOperation. Match exact (device_id,operation_id) retries after reauthorization. Changed content gives conflict. Check cross-device resource UUIDs separately.

Use a 200 batch envelope with per-item APPLIED, CONFLICT, REVIEW_REQUIRED, PENDING or REJECTED, result_version and error_code when applicable. Each item commits independently with its audit. Missing parent means retry, stale update means review. A verified conflicting withdrawal takes effect immediately as a hold even when deferred. For review resubmit protected data with the original ID and fingerprint, record reviewer and time. Corrected operations need fresh IDs.

OFFLINE_REVIEW_HOURS defaults to 72. At or beyond the window, or for suspect clocks, require review. Never expire unsynced work. Enforce local suspension on withdrawal immediately and send it first on reconnect. Never process offline voice. Upload consultation requests as OFFLINE encounters with PROVISIONAL status. A staff acceptance transition to OPEN requires verified identity and applicable consent before token generation. Finalize the staff acceptance interface, replay horizon and lost-device recovery before Phase 5. [Examples](fixtures/edges.json).
