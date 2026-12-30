# SwasthyaSetu shared API v1

Phase 1B design baseline for synthetic demonstrations. Only health exists today. This is a client contract, not evidence of implemented endpoints, provider access or clinical validation.

- [Shared conventions](standards.md) and [authentication and scope](authentication.md)
- [Phase 2 core, 14 operations](phase-2.md) and [Phase 3 triage, 10 operations](phase-3.md)
- [Provisional Phases 4 and 5, 41 operations](provisional.md)
- [Flutter integration](flutter.md) and [React integration](react.md)
- [26-table specification](../database-design.md) and [ER diagram](../database-er.md)
- Synthetic paired examples for [Phase 2](fixtures/phase-2.json), [Phase 3](fixtures/phase-3.json), [alternative flows](fixtures/variants.json) and [transport and edge cases](fixtures/edges.json).

Flutter and React share a Django REST backend. Only the backend touches PostgreSQL 16, language providers and the pinned Python engine. No client-side clinical decisions. No Redis, Celery, Firebase or BHASHINI. No database changes implied by these documents.

## Stable health operation

Public GET /api/health and GET /api/health/ remain aliases outside v1. No body. SELECT 1 succeeds with 200 and {"status":"ok","service":"swasthyasetu","database":"ok","triage_rules":"draft"}. Database failure gives 503 with status degraded and database unavailable. POST remains 405. This reports neither provider readiness nor clinical validation. Existing /admin/ is separate.

## Using the examples

Each JSON file is a synthetic list. Match id, method and path template. Substitute facility_id, patient_id, encounter_id and assessment_id with valid UUIDs. Fields named requires, scenario, error and response.status belong to the test harness. Send request.body or encode request.query, never the wrapper. Null query means none. Null response body means 204 or binary as indicated. No real cookie, key, audio or transcript fixture. Mock login strings cannot establish sessions.

Examples are independent snapshots. Reset data between cases, particularly consent and assessment revisions. The UUIDs ending 001, 002, 003, 004 and 005 denote a facility, patient, encounter, initial and resulting assessment. Use 004 for clarification and confirmation examples and 005 for override. For a linked scenario, supply authorized role-specific contexts, fresh grants, operation keys and the actual preceding IDs. Do not apply mutually exclusive outcomes to one revision.

## Release gates

Run the Flutter session spike before dependent screens. Require qualified clinical and governance review for consent wording, representatives, emergency instructions, disclosure exceptions, priority changes and retention. Verify voice handling and language quality separately. Freeze later routes with both client developers before implementation. This baseline neither changes the team lead's shared entry point nor authorizes Phase 2.
