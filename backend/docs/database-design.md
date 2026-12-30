# SwasthyaSetu database design

Phase 1B, Task 1 | Byte-2-Beds | Baseline dev c386a7a

Approved architecture with implementation details for review. PostgreSQL 16 only. This specification creates no database objects or API contracts. Use synthetic data exclusively. [Mermaid relationships](database-er.md)

## Implementation sequence

Read each row left to right. The schema sections follow the same order. The 17 core tables cover the demonstration through EmergencyAlert. FollowUp and all Phase 5 tables are extensions. No business migrations exist at this baseline.

- **Phase 2 (6)** — Facility → StaffMembership → Patient → ConsentRecord → Encounter → AuditLog.
- **Phase 3 (5)** — TriageRuleVersion → TriageAssessment → SymptomFinding → AssessmentConfirmation → ClinicalOverride.
- **Phase 4 (7)** — DoctorAvailability → Consultation → QueueCounter → QueueEntry → Referral → EmergencyAlert → FollowUp.
- **Phase 5 (8)** — ServiceArea → ASHAAssignment → Medicine → MedicineStock → Complaint → ComplaintEvent → SyncDevice → SyncOperation.

Keep Django User, Group and Permission. The five current apps remain. Add facilities for shared workforce scope, audit for cross-app accountability, inventory for batches and sync for device retries. No separate provider, dashboard, token reservation or identity registry. The logical names below map to Django app.Model, using Django's default physical table naming.

## Reading the specification

Each table inherits **B** plus the groups listed beside it. All fields are required with no default unless marked `?` (nullable, default NULL) or `=value`. Literal labels are strings. `ts` means TIMESTAMPTZ, `vN` VARCHAR(N), `nP_S` NUMERIC(P,S), `json` JSONB, `int` INTEGER and `bool` BOOLEAN. Other types are PostgreSQL names. `@Model` is a foreign key to the model PK. User means settings.AUTH_USER_MODEL with the existing Django key type. Logical index names omit the _id suffix.

| Group | Fields | Meaning |
|---|---|---|
| B | `id:uuid=random created_at:ts=now` | UUIDv4 PK, server receipt timestamp. Offline creators supply and retain the original UUID. |
| M | `updated_at:ts=now version:bigint=1` | Bump both on every accepted update. Positive version for optimistic concurrency. |
| F | `facility_id:@Facility` | Owning facility, server-authorized. |
| A | `created_by_id:@User` | Authenticated recorder or restricted system identity for an authorized automated event. Never accept a caller-supplied actor. |

Use UTC instants, Asia/Kolkata for local dates and server time for authoritative ordering. Use nonblank codes, positive revisions starting at one, nonnegative ages and durations. Pair age value and unit (DAYS, WEEKS, MONTHS or YEARS). Levels GREEN, YELLOW and RED correspond to proposed operational ranks 3, 2 and 1. Constrain priority to 1..3. Clinical routing remains pending review.

Enforce listed finite states, null combinations, bounds, PKs, unique keys and foreign keys in PostgreSQL. For same-facility relations add unique (id,facility_id) on referenced parents and composite foreign keys on children. For referral use source and destination scope separately. Global reference tables and User are exceptions. Role, date validity, allowed transitions and multi-row checks require transactionally enforced service rules. Index FK lookups, avoiding redundant indexes covered by existing leading keys. Use B-tree by default and validate plans in Phase 6.

## Schema by application and phase

### Phase 2

#### 1. facilities.Facility · B + M

```text
code:v30
name:v160
facility_type:v20
address:text?
village:v100?
block:v100?
district:v100
state:v100
pincode:v6?
latitude:n9_6?
longitude:n9_6?
contact_phone:v16?
is_active:bool=true
```

Unique code. Types SUB_CENTRE, PHC, CHC, DISTRICT_HOSPITAL, HOSPITAL. Require both coordinates or neither, latitude ±90 and longitude ±180. Six-digit PIN when known. Index (state,district,block).

#### 2. facilities.StaffMembership · B + M + F

```text
user_id:@User
role:v30
employee_code:v40?
specialization:v100?
registration_number:v80?
valid_from:date=today
valid_until:date?
is_active:bool=true
```

Unique (facility,user,role). End date cannot precede start. Check active user, facility, role and validity on each action. Index (user,facility,is_active). Deactivate old memberships instead of changing their identity.

#### 3. patients.Patient · B + M + F + A

```text
patient_number:v30?
user_id:@User?
full_name:v150
date_of_birth:date?
estimated_age_value:smallint?
estimated_age_unit:v10?
age_recorded_on:date?
sex:v20=UNKNOWN
phone:v16?
village:v120?
service_area_id:@ServiceArea?
preferred_language:v35?
guardian_name:v150?
guardian_phone:v16?
is_active:bool=true
archived_at:ts?
```

Unique (facility,patient_number) and (facility,user) when populated. Issue patient number centrally after sync. Phone is optional and nonunique. Use a nonfuture DOB, a complete estimated age triple or neither. Index (facility,phone), (facility,full_name) and later (facility,service_area). Add service_area_id in Phase 5.

#### 4. patients.ConsentRecord · B + F + A

```text
patient_id:@Patient
purpose:v40
decision:v15
consent_method:v25
policy_version:v30
language_code:v35
given_by:v20=PATIENT
representative_name:v150?
effective_at:ts
expires_at:ts?
previous_record_id:@ConsentRecord?
revision:int
review_pending:bool=false
```

Append only. Unique (patient,purpose,revision) and unique predecessor. Same patient and purpose across chain. GRANTED, DECLINED or WITHDRAWN. Expiry must follow effect. Lock patient before assigning next revision. Index via revision key. A stale grant never supersedes withdrawal.

**Conflicting withdrawal.** CHECK (NOT review_pending OR decision = 'WITHDRAWN'). Authenticate and bind the subject and purpose first. Under a patient row lock, a valid but stale or time-uncertain withdrawal appends a new WITHDRAWN revision pointing at the actual latest row, with review_pending=true and immediate server effect. Record the submitted predecessor and expected revision as audit identifiers. Commit the hold, audit and operation receipt before returning 202. Never roll the hold back as a conflict. Stale grants fail with 409. Phase 5 must apply this protective hold before deferring an aged withdrawal for review, including when a reviewer must later reconcile the original request.

The latest pending row blocks all processing for that patient and purpose, including provider fallback, even after expiry. Do not accept an intervening grant. Further withdrawals cannot clear a hold. An authorized consent reviewer locks the same patient and appends a reviewed WITHDRAWN successor with review_pending=false and an audit event. Only a separate fresh, verified grant can restore permission. See [consent operations](api/phase-2.md). Check current authority at dispatch, before saving results and on replay. Stop affected work, discard late results and never block emergency help.

#### 5. patients.Encounter · B + M + F + A

```text
patient_id:@Patient
encounter_type:v25=OPD
registration_mode:v25=SELF
assisted_by_id:@StaffMembership?
status:v25=OPEN
opened_at:ts=now
closed_at:ts?
age_value:smallint?
age_unit:v10?
age_source:v20?
```

Types OPD, EMERGENCY, FOLLOW_UP, REMOTE, REFERRAL. Modes SELF, ASHA_ASSISTED, STAFF_ASSISTED, OFFLINE. Status PROVISIONAL, OPEN, AWAITING_REVIEW, QUEUED, IN_CONSULTATION, COMPLETED, REFERRED or CANCELLED. Close after opening. Snapshot age at visit. Index (patient,opened_at) and (facility,status,opened_at).

#### 6. audit.AuditLog · B

```text
facility_id:@Facility?
actor_user_id:@User?
actor_membership_id:@StaffMembership?
actor_type:v20=USER
action:v60
entity_type:v60
entity_id:v64?
request_id:uuid=random
operation_id:uuid?
request_fingerprint:v64?
fingerprint_key_version:v24?
result_status:smallint?
outcome:v20=SUCCESS
metadata:json={}
occurred_at:ts=now
```

Append only. Require matching user and membership for staff. Null user only for identified system or anonymous event classes. Entity ID is a logical reference supporting integer and UUID keys. Index (facility,occurred_at), (actor_user,occurred_at), (entity_type,entity_id,occurred_at) and request_id.

**Online receipts, Phases 2-5.** One append-only AuditLog event with action OPERATION_RECEIPT per committed online mutation. Require facility, actor user, operation UUID, 64 lowercase hex fingerprint, key version, result status (200, 201, 202 or 204), entity type and result ID for receipts. Enforce all four receipt-only fields NULL otherwise. Enforce partial UNIQUE (facility_id, actor_user_id, operation_id) WHERE action = 'OPERATION_RECEIPT'. The operation UUID is the Idempotency-Key. A new server request_id correlates events for each HTTP attempt, never deduplicates work. Changing membership or route with the same key is a mismatch. No new table or FK.

1. Authenticate, authorize scope and validate syntax. Compute a server-only HMAC-SHA-256 over the canonical method, versioned concrete path, actor context including membership, concurrency preconditions and normalized request (sorted UTF-8 JSON keys, stable array order and explicit nulls). For voice include a keyed, transient digest of the exact bounded audio bytes, excluding multipart framing. Persist only the final fingerprint. Never log bodies, audio digests or keys. Keep versioned keys outside the DB in the configured secret environment for the retry horizon.
2. Check receipt before stale-version checks. On match recheck current object, purpose and role access, return original status and stable result reference with the currently authorized projection. Do not repeat side effects or restore historical PII. On mismatch reject key reuse. If a key version is unavailable require review, never blindly reapply. Retain receipt uniqueness through the maximum supported retry horizon, with no automatic expiry in the demo.
3. On a miss, perform bounded provider work outside DB locks. In one PostgreSQL transaction lock the owning record where present, recheck receipt, consent, versions and invariants, then write domain rows, business audit and receipt. A concurrent receipt uniqueness failure rolls back the entire loser. Read the winner in a fresh transaction and compare. Recheck for a winning receipt before reporting a competing resource conflict. No committed receipt for failures. This guarantees one committed database effect, not exactly-once external billing. Audit denials separately.
4. Phase 5 offline submissions use SyncOperation scoped by device and operation, without double receipts. Preserve resource UUIDs across channels. Hold resolution updates the original sync review state without applying the withdrawal twice. Retain the reviewed revision ID in allowlisted audit metadata.

### Phase 3

#### 7. triage.TriageRuleVersion · B + A

```text
version_code:v40
rules_snapshot:json
rules_checksum:v64
engine_version:v64
status:v20=DRAFT
doctor_validated:bool=false
validated_by_id:@StaffMembership?
validated_at:ts?
validation_notes:text?
```

Unique version_code. Immutable object snapshot of vocabulary, thresholds and dictionary versions plus engine revision. DRAFT requires false and no validation fields. VALIDATED requires true, authorized validator and timestamp. Validation creates a new version. No automatic approval.

#### 8. triage.TriageAssessment · B + F + A

```text
encounter_id:@Encounter
rule_version_id:@TriageRuleVersion
parent_assessment_id:@TriageAssessment?
revision:int
input_mode:v25
language_code:v35?
provider_code:v50?
provider_model:v80?
input_basis:v20=EXTRACTED
voice_consent_id:@ConsentRecord?
ai_consent_id:@ConsentRecord?
engine_level:v10
age_value:n8_2?
age_unit:v10?
duration_days:int?
reason_codes:json=[]
needs_clarification:bool=false
assessed_at:ts=now
```

Unique (encounter,revision). Earlier parent within encounter. Basis EXTRACTED, PATIENT_CONFIRMED or STAFF_REVIEWED. Pin consent to that patient and purpose. Require applicable permission before processing. Reason codes must be an allowlisted array. Global duration only for a single unambiguous duration. Index (facility,assessed_at).

#### 9. triage.SymptomFinding · B + F

```text
assessment_id:@TriageAssessment
concept_code:v80
concept_type:v20=SYMPTOM
assertion:v15=UNCERTAIN
source:v25
duration_value:n8_2?
duration_unit:v10?
duration_days:n10_2?
severity:v15?
confidence:n5_4?
sequence:smallint=1
```

Unique (assessment,concept_type,concept_code,sequence). Positive sequence. Validate SYMPTOM or RED_FLAG against frozen vocabulary. PRESENT, DENIED and UNCERTAIN are explicit. Missing row means unrecorded. Pair duration value and unit, allow HOURS in addition to age units. Confidence 0 to 1 if known. Index (facility,concept_code,assertion).

#### 10. triage.AssessmentConfirmation · B + F + A

```text
assessment_id:@TriageAssessment
decision:v20
confirmation_method:v25
confirmed_by:v20=PATIENT
language_code:v35?
result_assessment_id:@TriageAssessment?
confirmed_at:ts
```

Unique input and unique nonnull result. CONFIRMED or CORRECTED requires a distinct PATIENT_CONFIRMED child of the input in the same encounter. REJECTED or UNABLE_TO_CONFIRM requires null result. Record the respondent separately from the authenticated recorder. Write result, findings and decision atomically.

#### 11. triage.ClinicalOverride · B + F

```text
assessment_id:@TriageAssessment
doctor_id:@StaffMembership
previous_override_id:@ClinicalOverride?
previous_level:v10
new_level:v10
reason:text
revision:int
overridden_at:ts=now
```

Unique (assessment,revision) and unique predecessor. Authorized doctor only. Lock assessment. First previous level equals engine output, subsequent levels match the preceding decision for that assessment. Require a change and nonblank explanation. Never rewrite an earlier decision.

### Phase 4

#### 12. facilities.DoctorAvailability · B + M + F + A

```text
doctor_id:@StaffMembership
starts_at:ts
ends_at:ts
status:v20=SCHEDULED
capacity:int?
note:v250?
```

Doctor membership required. End after start, capacity positive. SCHEDULED, AVAILABLE, UNAVAILABLE or CANCELLED. Lock the doctor user before checking overlapping active intervals across sites. Index (facility,starts_at) and (doctor,starts_at).

#### 13. patients.Consultation · B + M + F + A

```text
encounter_id:@Encounter
doctor_id:@StaffMembership
assessment_id:@TriageAssessment?
started_at:ts=now
ended_at:ts?
clinical_notes:text?
diagnosis_summary:text?
care_plan:text?
status:v20=IN_PROGRESS
supersedes_id:@Consultation?
```

Doctor only. Assessment and predecessor must share encounter. Unique predecessor. FINALIZED requires end at or after start. Final notes are immutable, corrections supersede them. CANCELLED is terminal. Index (encounter,started_at).

#### 14. queueing.QueueCounter · B + M + F

```text
service_date:date
queue_code:v30=GENERAL_OPD
last_number:int=0
```

Unique (facility,service_date,queue_code). Counter nonnegative. Only the server allocates numbers. Keep historical counters.

#### 15. queueing.QueueEntry · B + M + F + A

```text
encounter_id:@Encounter
assessment_id:@TriageAssessment?
override_id:@ClinicalOverride?
counter_id:@QueueCounter
token_number:int
priority:smallint
priority_source:v20
status:v20=WAITING
assigned_doctor_id:@StaffMembership?
queued_at:ts=now
called_at:ts?
started_at:ts?
completed_at:ts?
cancelled_at:ts?
```

Unique (counter,token_number), positive token. Partial unique encounter where WAITING, CALLED or IN_PROGRESS. Other states COMPLETED, SKIPPED, CANCELLED. Match assessment to encounter and override to assessment. ENGINE requires assessment, CLINICIAN requires override, MANUAL_REVIEW requires authorized actor. Enforce ordered event times and terminal timestamps. Partial waiting index (counter,priority,queued_at,token_number).

#### 16. queueing.Referral · B + M + A

```text
source_facility_id:@Facility
destination_facility_id:@Facility
source_encounter_id:@Encounter
destination_encounter_id:@Encounter?
assessment_id:@TriageAssessment?
consultation_id:@Consultation?
referred_by_id:@StaffMembership
accepted_by_id:@StaffMembership?
sharing_consent_id:@ConsentRecord?
priority:smallint
reason:text
handoff_summary:text?
status:v20=REQUESTED
referred_at:ts=now
accepted_at:ts?
completed_at:ts?
```

Distinct facilities. Verify each encounter and actor against its side. Assessment and consultation belong to source encounter. Partial unique (source_encounter,destination_facility) for REQUESTED, ACCEPTED, IN_TRANSIT or RECEIVED. Terminal COMPLETED, DECLINED or CANCELLED. Acceptance needs accepting staff and time. Completion needs destination encounter and time. Index (destination_facility,status,priority) and (source_facility,status,referred_at).

#### 17. alerts.EmergencyAlert · B + M + F + A

```text
encounter_id:@Encounter?
assessment_id:@TriageAssessment?
referral_id:@Referral?
alert_type:v40
deduplication_key:v150
status:v20=OPEN
triggered_at:ts=now
acknowledged_by_id:@StaffMembership?
acknowledged_at:ts?
resolved_by_id:@StaffMembership?
resolved_at:ts?
resolution_note:text?
```

Unique (facility,deduplication_key). MANUAL_EMERGENCY may be unlinked. TRIAGE_REVIEW and CLINICIAN_ESCALATION require encounter. URGENT_REFERRAL requires participating facility and referral. Assessment must match encounter. OPEN, ACKNOWLEDGED, RESOLVED or CANCELLED. Preserve acknowledgement and resolution actors and times. Partial index (facility,triggered_at) for open and acknowledged.

#### 18. patients.FollowUp · B + M + F + A

```text
consultation_id:@Consultation
scheduled_for:date
assigned_to_id:@StaffMembership?
follow_up_type:v25=FACILITY_VISIT
instructions:text?
status:v20=SCHEDULED
completed_encounter_id:@Encounter?
completed_at:ts?
```

FACILITY_VISIT, PHONE or ASHA_VISIT. SCHEDULED, MISSED, CANCELLED or COMPLETED. Completion requires time and encounter for same patient. Index (facility,status,scheduled_for) and (assigned_to,scheduled_for).

### Phase 5

#### 19. facilities.ServiceArea · B + M + F

```text
code:v30
name:v120
area_type:v20=VILLAGE
block:v100?
pincode:v6?
is_active:bool=true
```

Unique (facility,code). Add optional Patient.service_area_id after this table. Avoid household coordinates.

#### 20. facilities.ASHAAssignment · B + M + F + A

```text
asha_id:@StaffMembership
service_area_id:@ServiceArea
assigned_from:date=today
assigned_until:date?
is_active:bool=true
```

ASHA membership required. End cannot precede start. Partial unique (asha,service_area) where active. Check dates and facility on access. Index (service_area,is_active).

#### 21. inventory.Medicine · B + M + A

```text
medicine_code:v40
generic_name:v150
strength:v60?
dosage_form:v50
stock_unit:v30
is_active:bool=true
```

Global catalogue. Unique medicine_code. Deactivate obsolete entries. All quantities use the named stock unit.

#### 22. inventory.MedicineStock · B + M + F

```text
medicine_id:@Medicine
batch_number:v80
quantity_available:int
expires_on:date?
last_verified_at:ts
verified_by_id:@StaffMembership
```

Unique (facility,medicine,batch_number). Nonnegative quantity. Authorized verifier required. Index (facility,last_verified_at) and expires_on. Do not count expired, stale or unknown-expiry stock as confirmed available.

#### 23. cmo.Complaint · B + M + F + A

```text
complaint_number:v40
patient_id:@Patient?
encounter_id:@Encounter?
category:v40
description:text
status:v25=SUBMITTED
assigned_to_id:@StaffMembership?
escalation_level:smallint=0
submitted_at:ts=now
due_at:ts?
resolved_at:ts?
```

Unique complaint_number. Nonnegative escalation level. Match patient and encounter if both given. SUBMITTED, UNDER_REVIEW, ESCALATED, RESOLVED, CLOSED or REOPENED. Require resolution time for RESOLVED and CLOSED. Index (facility,status,submitted_at), (assigned_to,status) and (status,due_at).

#### 24. cmo.ComplaintEvent · B + F + A

```text
complaint_id:@Complaint
event_type:v30
from_status:v25?
to_status:v25
assigned_to_id:@StaffMembership?
note:text?
occurred_at:ts=now
```

Append only. Record submissions, assignments, comments, escalations, resolutions, reopenings and closure. Lock complaint, check prior state and update current state in same transaction. Index (complaint,occurred_at).

#### 25. sync.SyncDevice · B + M + F

```text
user_id:@User
installation_id:uuid
platform:v20
app_version:v40?
last_seen_at:ts?
last_sync_at:ts?
revoked_at:ts?
is_active:bool=true
```

Unique (facility,user,installation_id). Client installation UUID is never a credential. Revoked devices must be inactive. Check user and scope on every upload.

#### 26. sync.SyncOperation · B + F + A

```text
device_id:@SyncDevice
operation_id:uuid
entity_type:v50
entity_id:uuid
operation_type:v15
base_version:bigint?
result_version:bigint?
payload_digest:v64
status:v20=PENDING
client_created_at:ts
processed_at:ts?
error_code:v60?
reviewed_by_id:@StaffMembership?
reviewed_at:ts?
```

Unique (device,operation_id). Client operation UUID. Allowlisted entity UUID reference. CREATE, UPDATE or ARCHIVE. Positive versions when present. UPDATE and ARCHIVE require base version. PENDING, REVIEW_REQUIRED, APPLIED, CONFLICT or REJECTED. Review fields paired. Index (facility,status,created_at).

## Access without an account

- Public emergency assistance is available before login, consent, triage or registration. Include locally available help instructions and an approved calling option even offline. Never imply that an offline request reached staff. No database write is necessary to show help. Staff may record a facility-scoped manual alert without patient identifiers and link it later after verification. No public clinical record lookup or anonymous direct database writes.
- Guests can prepare an ephemeral pictorial or text request without a phone or account. For durable assisted intake, authorized staff verify the facility, patient or representative and applicable consent, then record the request under their own identity. Clear shared-screen state on exit. Do not expose patient lists to guests. Unattended anonymous remote submission is outside this baseline.
- Signed-in patients may access only expressly linked records. Link a login only after staff verification. UUID, phone, token and patient number alone never authorize access. Assisted patients without accounts obtain updates via authorized staff after identity checks.
- Require active facility membership plus capability. ASHA workers handle assigned cases and, once available, service areas. Reception handles intake and queue administration, doctors handle clinical review and overrides, pharmacists update stock, facility administrators manage operations, and CMO staff see authorized aggregates and assigned escalations. Before area assignments exist require explicit staff supervision for ASHA intake. No role grants blanket clinical access. Platform administration is separate.
- Scope reads, writes, searches, exports and sync downloads. Deny by default. Use a restricted runtime database role separate from migrations. Before a real pilot add and test PostgreSQL row-level policies with transaction-local scope, no bypass privileges and explicit handoff policies. Composite keys protect integrity, not read permissions.

## Consent, referrals and assessment history

Use separate purposes CARE_REGISTRATION, VOICE_PROCESSING, AI_ASSISTANCE, REFERRAL_SHARING and FOLLOW_UP_CONTACT. Check the current effective unexpired decision before each applicable use. Record policy, language, respondent and method (tap, assisted confirmation, guardian or staff-attested verbal decision). A withdrawal blocks further processing in scope. Resolve uncertain or offline decisions with staff. No emergency help screen depends on consent. Any disclosure exception awaits qualified approval.

The source facility owns its patient record. Verify authorization and the source patient's sharing grant before disclosing the minimum handoff summary. Keep source notes private. Destination staff check identity locally, match or register a local patient, then link the destination encounter under lock and audit both actions. Do not auto-merge by phone or name. Do not grant access to the source chart via the referral FK. If authority is unclear, withhold disclosure pending review.

Use TEXT, VOICE, PICTORIAL, DICTIONARY or ASSISTED with optional provider metadata. Sarvam is primary, AI4Bharat secondary. Verify Dehwali Bhili support with speakers before enabling it. Use local dictionaries, pictograms or ASHA assistance where recognition is unavailable. BHASHINI is excluded. No provider-specific columns or tables.

Never persist raw voice in client storage, uploads, temporary files, logs, provider retention or backups. Verify provider terms and processing settings before enabling voice. Transcript persistence is disabled by default and no transcript column is proposed. Persist allowlisted codes rather than raw engine reason, unclear text or read-back. Regenerate summaries from the pinned vocabulary. The current engine returns symptom and red-flag IDs, a single duration, age, level and draft metadata. It does not yet resolve negation, contractions or multiple durations reliably. Do not invent certainty or copy one duration to every finding.

Keep extracted findings frozen. After read-back write a complete new result revision even when the patient accepts the original. Tap, attested voice, pictorial and assisted confirmations identify the respondent separately from staff. Unconfirmed findings remain unconfirmed. Lock the encounter when allocating revisions. Patient confirmation does not validate clinical rules. Only doctors can override. A reassessment must not silently cancel a clinical instruction. Require explicit review before changing the active queue priority and audit the transition.

## Queue integrity and emergency access

In one transaction lock the encounter, check authorization and eligibility, and return its existing active entry on retry. Reject PROVISIONAL or unaccepted requests. Upsert the counter by facility, service date and queue, atomically incrementing last_number from zero or inserting one and returning the allocated value. Insert the entry before commit. Never use MAX plus one. The server owns token allocation. Derive position by priority, queued_at and token_number within the counter. Lock the selected waiting row when calling a patient. Validate concurrent calls and retries before the demo.

Route emergency assistance independently of the queue. Deduplicate staff alerts per facility. Dashboard polling suffices for the prototype and cannot guarantee delivery. Clinical escalation, response times and priority precedence await qualified review.

## Offline synchronization

Authenticated users on authorized devices can create local patients and provisional consultation requests using stable UUIDs. A request is an Encounter with registration_mode OFFLINE and status PROVISIONAL. It creates no Consultation, appointment guarantee, official token or queue position. On reconnection staff reconcile identities, consent and duplicates before accepting the encounter. Use server acceptance time for queue entry. Never backdate priority from device time.

1. Protect a durable client outbox per user and facility. Keep only structured data. Show pending age, failed attempts and actionable conflicts. Never silently discard unsynchronized records, including on logout, app upgrade, expiry or device revocation. Lock access and provide authorized recovery.
2. Use configurable OFFLINE_REVIEW_HOURS, default **72** for the demo. At or beyond 72 hours from local creation flag pending items for review. Recheck on upload using server time. Unknown or suspect clocks also require review. This window is neither a deletion deadline nor a guarantee of acceptance.
3. Authenticate user, device and facility on every upload. Order parents before children. Claim (device,operation_id) atomically and compare a keyed fingerprint of canonical content. Identical applied retries return the original result after reauthorization. Changed content under the same operation ID is a conflict. Check record UUID separately across devices.
4. Apply the domain write, audit and receipt together. Stale base versions, uncertain identity, missing parents and conflicting consents require retry or review. Do not overwrite newer data. For REVIEW_REQUIRED keep the payload protected on the device and resubmit it with the same ID and digest for authorized review. Require reviewer and time. Corrected submissions receive new operation IDs linked through audit metadata.
5. Remove the local pending copy only after durable acknowledgement or explicit documented resolution. Keep unresolved conflicts visible. Refresh only the authorized working set. Retain receipts beyond the supported replay horizon, which is separate from the 72-hour review threshold. Add a cursor-based change feed only if measured volume requires it.

## Retention, trade-offs and open decisions

Protect referenced records from cascading deletion. Archive patients, deactivate facilities, memberships and medicines, revoke devices and preserve immutable consent, rule, assessment, finding, confirmation, override, finalized consultation, complaint event and audit history. Permit corrections by new linked records. Limit destructive maintenance to a governed process covering backups. Log access, changes, denials, sharing and resolution with allowlisted metadata only. Exclude secrets, raw payloads, notes and transcripts. Restrict audit updates and deletions at the database privilege layer.

Facility-local identity permits duplicates across facilities in exchange for narrower disclosure. Historical ages, snapshots and queue priorities deliberately preserve decisions at the time. Dashboard counts, stock freshness and queue position remain derived. Stock freshness uses a separate configurable provisional 24-hour threshold. Batch tracking omits procurement and dispensing. The sync ledger and audit log use allowlisted logical entity references, so validate target existence and scope in the service. No Redis, Celery, Firebase or SQLite.

| Dependency | Required decision or verification |
|---|---|
| Qualified clinical review | Validate rules, age and duration interpretation, emergency wording and routing, override handling and queue precedence. Rules remain draft and doctor_validated=false. |
| Consent and governance review | Approve guardian authority, verification for unregistered patients, disclosure exceptions, grievance access, contact permission, retention, erasure and backup handling before real use. |
| Team and pilot operations | Confirm approved emergency contact routes and offline instructions, staff capabilities, CMO scope, complaint deadlines, doctor scheduling conflicts and stock freshness policy. |
| Language and privacy review | Verify provider retention, language coverage, locally reviewed concepts and read-back quality. No voice processing until safeguards are demonstrated. |
| Offline and security review | Agree on replay retention, lost-device recovery, local protection, clock tolerances, staff review ownership and tests for cross-facility access and concurrent retries. |
| Shared contract | [Phase 1B API baseline](api/README.md). Phase 4 and 5 routes remain provisional. |
