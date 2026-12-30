# Shared conventions

[Overview](README.md) · [Access rules](authentication.md) · [Database receipt and consent rules](../database-design.md)

## Wire format

Use /api/v1/ with trailing slashes and lowercase paths. Add optional fields compatibly. Version breaking changes under a new major prefix. Clients tolerate additional response properties and fail closed on unknown permissions, clinical states or confirmation values. Reject unknown write fields. JSON UTF-8, snake_case, uppercase business enums, application/json for Accept and JSON writes. Exceptions for voice input and read-back are in [Phase 3](phase-3.md). Protected responses and CSRF use Cache-Control: no-store.

Use UUIDv4 strings for application IDs, integers for Django users, UTC ISO 8601 instants with Z, YYYY-MM-DD for calendar dates and Asia/Kolkata for service days. Serialize precise decimals as strings. Language tags use BCP 47 or agreed private-use tags. Optional fields may be absent. Send null only for nullable fields. PATCH omission preserves existing values. Never accept caller-defined actors, timestamps of record, rule validation or server allocations.

Return a single resource directly. Lists use results plus pagination {page,page_size,has_next,has_previous}. Default 20, positive pages, maximum 100. Order stably with ID tie-breaker. Allow only documented filters. Small fixed sets such as current consents, questions and catalogues are unpaged. Keep patient names, phone and complaints out of URLs. Log route templates instead of full paths. Every attempt gets a fresh server X-Request-ID. Client correlation hints are untrusted.

## Writes and replay

In operation headers, key means a mandatory UUIDv4 Idempotency-Key, distinct from the resource UUID and X-Request-ID. Require it on durable writes including PATCH, not login, logout, search or generation of transient speech. Keep the same key, actor, scope, payload and preconditions for a network retry. A deliberate edit uses a new key. Receipt lookup precedes mutable version checks after authentication and authorization.

The database specification defines the partial unique (facility,actor,operation) receipt, canonical keyed fingerprint, concurrent loser rollback and atomic business audit. Include concrete path and membership in the fingerprint. Replays return the committed result ID and status with current permitted fields. Never repeat the action. An inaccessible result is withheld. Reuse with changed content gives 409 IDEMPOTENCY_KEY_REUSED. In-flight work can return 409 OPERATION_IN_PROGRESS with Retry-After. The guarantee covers one committed domain change, not provider billing. Use SyncOperation instead for offline uploads. A reviewed withdrawal receipt always reports its original disposition. Check latest consent before relying on it.

Mutable detail GET and PATCH return ETag with a quoted numeric version, e.g. "3". Require If-Match on PATCH. Missing gives 428 VERSION_REQUIRED, mismatch 412 VERSION_CONFLICT. Check atomically and increment version. Immutable revisions use explicit predecessor and expected revision under lock, returning 409 on conflict. Never replace clinical history.

## Status and error contract

Success 200 read/update, 201 creation, 202 held for review, 204 no content. Each detailed operation includes a representative error. Inherit applicable errors below even if omitted from the individual example.

| HTTP | Code and use |
|---|---|
| 400 | VALIDATION_ERROR for malformed JSON, missing headers or invalid fields |
| 401 | AUTHENTICATION_REQUIRED or SESSION_EXPIRED. Normalize missing session separately from CSRF failure. |
| 403 | PERMISSION_DENIED, CSRF_FAILED, CONSENT_REQUIRED or CONSENT_REVIEW_PENDING |
| 404 | RESOURCE_NOT_FOUND including hidden cross-facility objects |
| 405 | METHOD_NOT_ALLOWED |
| 409 | Business conflict, RECORD_ID_CONFLICT or operation-key conflict |
| 412 / 428 | Stale or missing mutation precondition |
| 413 / 415 | PAYLOAD_TOO_LARGE or UNSUPPORTED_MEDIA_TYPE |
| 422 | INPUT_UNCLEAR when no usable input, or unsupported language or catalogue |
| 429 | RATE_LIMITED with Retry-After in seconds |
| 500 | INTERNAL_ERROR without tracebacks |
| 502 / 503 / 504 | PROVIDER_RESPONSE_INVALID, SERVICE_UNAVAILABLE or PROVIDER_TIMEOUT |

Errors always contain error.code, display message, fields (map of field to string array or empty object), retryable boolean and request_id matching X-Request-ID. Branch on code. Never echo sensitive input or expose provider errors.

## Demo budgets

Timeouts in seconds and maximum extra attempts: health 5/1, GET 10/2, keyed registration, encounter and text 15/1, voice 40/0, read-back 20/1, sync 30 with bounded exponential backoff. Retry only eligible network errors, retryable 502/503/504, OPERATION_IN_PROGRESS or 429, with jitter and Retry-After. No automatic resubmission of audio, overrides, login, consent conflicts or stale updates. Reconcile uncertain results by reading history first.

Proposed per-minute ceilings: login 5 per account and source, search and registration 20 each per user, voice 6, read-back 12, text 20, general 120 per user, queue polling 12 per user, sync 10 per device. Public catalogues and bootstrap use a source limit of 60. Single-process DRF throttles are best effort. Verify deployment-wide limits before a pilot. Local emergency help is independent of network, limits and session.
