# Phase 3 · AI-assisted intake

[Overview](README.md) · [Authentication and role codes](authentication.md) · [Headers, shared errors and retries](standards.md) · [Full examples](fixtures/phase-3.json) · [Variants](fixtures/variants.json)

Each operation inherits applicable shared errors. Examples show request body or GET query, success and one full error. Null query means no parameters. Audio markers are transport annotations only. All scoped actions also verify User, Facility and applicable StaffMembership or patient link.

## Assessment format and invariants

All detailed responses use the objects in [Phase 3 examples](fixtures/phase-3.json). The rules object maps version_code, status and doctor_validated from the pinned TriageRuleVersion. Current draft-0.1.0 is a synthetic label. Keep DRAFT and false visible even after confirmation or override. These proposals require future changes to the current text engine for negation, contractions, infant ages and independent durations. No diagnosis or clinical clearance. Never use output to delay emergency help.

Resolve every assessment through a scoped, eligible encounter. For processing require current care and AI_ASSISTANCE permissions, and VOICE_PROCESSING for voice. Recheck the same patient and purpose, not just the supplied UUID. Read-back provider disclosure requires applicable voice permissions too. Reject closed, provisional or superseded inputs for ordinary writes. Recheck authority and revision after external work. Lock patient then encounter for revision allocation. Insert complete immutable assessment and SymptomFinding rows atomically. Record the actual rule version and consent IDs, use the visit age snapshot, never accept client levels, provider selection or rule approval.

Findings require concept_code and assertion PRESENT, DENIED or UNCERTAIN. Unmentioned means unrecorded. Resolve concept_type (SYMPTOM or RED_FLAG), sequence and source server-side. Duration is optional {value:nonnegative decimal string,unit:HOURS/DAYS/WEEKS/MONTHS/YEARS}. Store per finding and normalize only where meaningful. Do not copy one duration across symptoms. Confidence is null without meaningful calibration. Only allowlisted reason_codes persist. Questions use deterministic question_id derived from the pinned catalogue, finding and revision context. Return clarification for ambiguity, 422 for unusable input and staff help when unresolved. Do not assume an unreviewed low-priority result is safe.

Language requested and route describe this processing attempt. Persist only resolved language_code, input_mode and optional provider_code/model. On later GET return null for unavailable transient request metadata. Compute effective_level from authorized override history, confirmation_status from input or result confirmation relation, questions and read_back from structured findings. No raw reason, unclear tokens or transcripts. Return read_back null until safe reviewed text is available. History is a summary. Doctor detail may additionally include overrides ordered by revision, each with previous_level, new_level, revision, reason, doctor_id and overridden_at. Suppress private notes elsewhere.

## Clarification, confirmation and review

P3-07 creates an EXTRACTED child with full revised findings, sources and fresh rule execution. It does not confirm. P3-08 permits TAP, VOICE_ATTESTED, PICTORIAL, ASHA_ASSISTED or STAFF_ASSISTED with verified responding person. Exactly one final decision per input. CONFIRMED copies the full accepted findings to a distinct PATIENT_CONFIRMED child. CORRECTED requires 1–50 ADD (new concept and assertion) or REPLACE (existing finding_id and assertion) operations with optional duration. Explicit null clears duration. Validate all codes, same-assessment references and scope. Recompute the full child, preserving extracted history. Both decisions require a new result_assessment_id. REJECTED and UNABLE_TO_CONFIRM require no corrections or result ID and return result_assessment:null. Record confirmed_at server-side. An unresolved answer still needs review.

P3-09 changes only effective priority. Preserve the original engine level and every override. Never silently clear instructions on reassessment. Require clinician review before changing an active priority, then update any eligible queue entry and audit together in Phase 4. Audit ASSESSMENT_CREATED, ASSESSMENT_VIEWED, ASSESSMENT_CLARIFIED, ASSESSMENT_CONFIRMED or corresponding rejection, CLINICAL_OVERRIDE and provider outcomes by identifiers only.

## Language and audio boundary

Use approved local NLP for supported text. Sarvam is primary for external language processing, AI4Bharat secondary only with applicable consent, verified quality and retention controls. Dehwali Bhili stays pending speaker and model verification. The private tag x-dehwali-bhili is illustrative. Offer reviewed local dictionary concepts, pictograms or supervised ASHA assistance when uncertain. Never infer support from a detected tag. Transcription and translation are transient. No direct provider clients or arbitrary TTS text.

Before intake check session, scope and applicable grants. Bound the entire multipart request to 1.1 MiB, metadata to 8 KiB and one WAV PCM audio part to 1 MiB, mono 16 kHz 16-bit, 20 seconds maximum. Validate decoded format and duration, reject excess before spooling. Verify current consent IDs before forwarding. Limit memory and concurrent requests. Disable persistent recording, disk fallback, temporary files, proxy buffering to disk, body logs, crash captures, caches and provider retention. Release buffers on errors and cancellation. Never automatically resend voice. Disable the route until verified end to end. P3-10 sends only permitted read-back concepts or reviewed wording, streams audio/wav inline with no-store and no file URL. Return JSON fallback errors for unsupported language, outage or timeout.

## Operations

### P3-01 · Discover enabled input routes

**GET** `/api/v1/triage/languages/`

- Client: Both. Access: Public. Requirements: public.
- Entities: Configuration.
- Input and checks: Query interface_language?:tag. Return tested capabilities per mode. Disabled or unverified languages must advertise accessible fallback, never provider secrets.
- Success: 200. Example failure: 503 LANGUAGE_CATALOGUE_UNAVAILABLE.

```json
{
  "request": {
    "query": {
      "interface_language": "en-IN"
    }
  },
  "response": {
    "status": 200,
    "body": {
      "catalogue_version": "demo-1",
      "languages": [
        {
          "code": "hi-IN",
          "text": true,
          "voice_input": true,
          "audio_read_back": true,
          "pictorial": true,
          "status": "ENABLED"
        },
        {
          "code": "x-dehwali-bhili",
          "text": false,
          "voice_input": false,
          "audio_read_back": false,
          "pictorial": true,
          "status": "PENDING_VERIFICATION",
          "fallbacks": [
            "PICTORIAL",
            "ASHA_ASSISTED"
          ]
        }
      ]
    }
  },
  "error": {
    "status": 503,
    "body": {
      "error": {
        "code": "LANGUAGE_CATALOGUE_UNAVAILABLE",
        "message": "Use bundled accessibility options.",
        "fields": {},
        "retryable": true
      },
      "request_id": "00000000-0000-4000-8000-000000000514"
    }
  }
}
```

### P3-02 · Load reviewed pictograms and labels

**GET** `/api/v1/triage/concepts/`

- Client: Both. Access: Public. Requirements: public.
- Entities: TriageRuleVersion.
- Input and checks: Query language_code:tag, mode?:PICTORIAL/DICTIONARY. Expose approved codes, labels and bundled asset keys, never the full rules snapshot.
- Success: 200. Example failure: 404 CATALOGUE_LANGUAGE_UNAVAILABLE.

```json
{
  "request": {
    "query": {
      "language_code": "hi-IN",
      "mode": "PICTORIAL"
    }
  },
  "response": {
    "status": 200,
    "body": {
      "catalogue_version": "demo-1",
      "language_code": "hi-IN",
      "concepts": [
        {
          "code": "cough",
          "type": "SYMPTOM",
          "label": "खांसी",
          "pictogram_key": "symptom_cough"
        }
      ]
    }
  },
  "error": {
    "status": 404,
    "body": {
      "error": {
        "code": "CATALOGUE_LANGUAGE_UNAVAILABLE",
        "message": "Use the default pictorial catalogue.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000515"
    }
  }
}
```

### P3-03 · Extract and assess typed or structured symptoms

**POST** `/api/v1/encounters/{encounter_id}/assessments/`

- Client: Both. Access: P supervised-A assisted-R D. Requirements: session, CSRF, scope, key.
- Entities: Encounter, ConsentRecord, TriageRuleVersion, TriageAssessment, SymptomFinding, AuditLog.
- Input and checks: id:uuid, input_mode:TEXT/PICTORIAL/DICTIONARY/ASSISTED, language_code:tag or auto, ai_consent_id:uuid, parent_assessment_id?:uuid. TEXT takes only text:string(2000). Other modes require catalogue_version and 1–50 findings, no text. ASSISTED is staff only. Validate pinned vocabulary.
- Success: 201. Example failure: 422 UNKNOWN_CONCEPT.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000004",
      "language_code": "hi-IN",
      "ai_consent_id": "00000000-0000-4000-8000-000000000011",
      "input_mode": "TEXT",
      "text": "तीन दिन से खांसी है"
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000004",
      "encounter_id": "00000000-0000-4000-8000-000000000003",
      "revision": 1,
      "parent_assessment_id": null,
      "input_mode": "TEXT",
      "input_basis": "EXTRACTED",
      "language": {
        "requested": "hi-IN",
        "detected": "hi-IN",
        "route": "LOCAL_NLP"
      },
      "engine_level": "YELLOW",
      "effective_level": "YELLOW",
      "reason_codes": [
        "DURATION_THRESHOLD"
      ],
      "findings": [
        {
          "id": "00000000-0000-4000-8000-000000000008",
          "concept_code": "cough",
          "concept_type": "SYMPTOM",
          "assertion": "PRESENT",
          "source": "NLP",
          "duration": {
            "value": "3",
            "unit": "DAYS"
          },
          "confidence": null,
          "sequence": 1
        }
      ],
      "needs_clarification": false,
      "questions": [],
      "confirmation_status": "PENDING",
      "read_back": {
        "language_code": "hi-IN",
        "text": "तीन दिन से खांसी है। क्या यह सही है?"
      },
      "rules": {
        "version": "draft-0.1.0",
        "status": "DRAFT",
        "doctor_validated": false
      },
      "clinical_review_required": true,
      "assessed_at": "2026-12-31T04:30:00Z"
    }
  },
  "error": {
    "status": 422,
    "body": {
      "error": {
        "code": "UNKNOWN_CONCEPT",
        "message": "Refresh the approved catalogue.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000516"
    }
  }
}
```

### P3-04 · Transcribe in memory and assess

**POST** `/api/v1/encounters/{encounter_id}/voice-assessments/`

- Client: Both. Access: P supervised-A assisted-R D. Requirements: session, CSRF, scope, key.
- Entities: Encounter, ConsentRecord, TriageRuleVersion, TriageAssessment, SymptomFinding, AuditLog.
- Input and checks: Multipart metadata JSON with id:uuid, language_code:tag or auto, voice_consent_id:uuid and ai_consent_id:uuid plus one binary audio part. Enforce both grants and limits below. No transcript response.
- Success: 201. Example failure: 422 VOICE_LANGUAGE_UNSUPPORTED.

```json
{
  "request": {
    "body": {
      "metadata": {
        "id": "00000000-0000-4000-8000-000000000004",
        "language_code": "hi-IN",
        "ai_consent_id": "00000000-0000-4000-8000-000000000011",
        "voice_consent_id": "00000000-0000-4000-8000-000000000010"
      },
      "audio": "<binary omitted>"
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000004",
      "encounter_id": "00000000-0000-4000-8000-000000000003",
      "revision": 1,
      "parent_assessment_id": null,
      "input_mode": "VOICE",
      "input_basis": "EXTRACTED",
      "language": {
        "requested": "hi-IN",
        "detected": "hi-IN",
        "route": "PRIMARY"
      },
      "engine_level": "YELLOW",
      "effective_level": "YELLOW",
      "reason_codes": [
        "DURATION_THRESHOLD"
      ],
      "findings": [
        {
          "id": "00000000-0000-4000-8000-000000000008",
          "concept_code": "cough",
          "concept_type": "SYMPTOM",
          "assertion": "PRESENT",
          "source": "NLP",
          "duration": {
            "value": "3",
            "unit": "DAYS"
          },
          "confidence": null,
          "sequence": 1
        }
      ],
      "needs_clarification": false,
      "questions": [],
      "confirmation_status": "PENDING",
      "read_back": {
        "language_code": "hi-IN",
        "text": "तीन दिन से खांसी है। क्या यह सही है?"
      },
      "rules": {
        "version": "draft-0.1.0",
        "status": "DRAFT",
        "doctor_validated": false
      },
      "clinical_review_required": true,
      "assessed_at": "2026-12-31T04:30:00Z"
    }
  },
  "error": {
    "status": 422,
    "body": {
      "error": {
        "code": "VOICE_LANGUAGE_UNSUPPORTED",
        "message": "Use pictograms or staff assistance.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000517"
    }
  }
}
```

### P3-05 · Read a revision and its questions

**GET** `/api/v1/assessments/{assessment_id}/`

- Client: Both. Access: P supervised-A assisted-R D. Requirements: session, scope.
- Entities: Encounter, TriageAssessment, SymptomFinding, ClinicalOverride, AssessmentConfirmation, TriageRuleVersion, AuditLog.
- Input and checks: No body. Filter by encounter access. Staff assistants see only the supervised intake. Private override notes restricted to doctors.
- Success: 200. Example failure: 404 RESOURCE_NOT_FOUND.

```json
{
  "request": {
    "query": null
  },
  "response": {
    "status": 200,
    "body": {
      "id": "00000000-0000-4000-8000-000000000004",
      "encounter_id": "00000000-0000-4000-8000-000000000003",
      "revision": 1,
      "parent_assessment_id": null,
      "input_mode": "TEXT",
      "input_basis": "EXTRACTED",
      "language": {
        "requested": "hi-IN",
        "detected": "hi-IN",
        "route": "LOCAL_NLP"
      },
      "engine_level": "YELLOW",
      "effective_level": "YELLOW",
      "reason_codes": [
        "UNCLEAR_INPUT"
      ],
      "findings": [
        {
          "id": "00000000-0000-4000-8000-000000000008",
          "concept_code": "cough",
          "concept_type": "SYMPTOM",
          "assertion": "UNCERTAIN",
          "source": "NLP",
          "duration": null,
          "confidence": null,
          "sequence": 1
        }
      ],
      "needs_clarification": true,
      "questions": [
        {
          "question_id": "presence_1",
          "finding_id": "00000000-0000-4000-8000-000000000008",
          "type": "ASSERTION",
          "options": [
            "PRESENT",
            "DENIED",
            "UNCERTAIN"
          ],
          "prompt": "Are you experiencing a cough?"
        }
      ],
      "confirmation_status": "PENDING",
      "read_back": null,
      "rules": {
        "version": "draft-0.1.0",
        "status": "DRAFT",
        "doctor_validated": false
      },
      "clinical_review_required": true,
      "assessed_at": "2026-12-31T04:30:00Z"
    }
  },
  "error": {
    "status": 404,
    "body": {
      "error": {
        "code": "RESOURCE_NOT_FOUND",
        "message": "Assessment unavailable.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000518"
    }
  }
}
```

### P3-06 · Review assessment history

**GET** `/api/v1/encounters/{encounter_id}/assessments/`

- Client: Both. Access: P D. Requirements: session, scope.
- Entities: Encounter, TriageAssessment, TriageRuleVersion, ClinicalOverride, AssessmentConfirmation, AuditLog.
- Input and checks: Pagination only. Newest revision first. Include parent links and authorized override summaries. P sees only permitted own history.
- Success: 200. Example failure: 403 ASSESSMENT_HISTORY_DENIED.

```json
{
  "request": {
    "query": {
      "page": 1
    }
  },
  "response": {
    "status": 200,
    "body": {
      "results": [
        {
          "id": "00000000-0000-4000-8000-000000000005",
          "revision": 2,
          "input_basis": "PATIENT_CONFIRMED",
          "parent_assessment_id": "00000000-0000-4000-8000-000000000004",
          "engine_level": "YELLOW",
          "effective_level": "YELLOW",
          "rules": {
            "version": "draft-0.1.0",
            "status": "DRAFT",
            "doctor_validated": false
          },
          "confirmation_status": "CONFIRMED"
        },
        {
          "id": "00000000-0000-4000-8000-000000000004",
          "revision": 1,
          "input_basis": "EXTRACTED",
          "parent_assessment_id": null,
          "engine_level": "YELLOW",
          "effective_level": "YELLOW",
          "rules": {
            "version": "draft-0.1.0",
            "status": "DRAFT",
            "doctor_validated": false
          },
          "confirmation_status": "CONFIRMED"
        }
      ],
      "pagination": {
        "page": 1,
        "page_size": 20,
        "has_next": false,
        "has_previous": false
      }
    }
  },
  "error": {
    "status": 403,
    "body": {
      "error": {
        "code": "ASSESSMENT_HISTORY_DENIED",
        "message": "History access denied.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000519"
    }
  }
}
```

### P3-07 · Answer structured questions

**POST** `/api/v1/assessments/{assessment_id}/clarifications/`

- Client: Both. Access: P supervised-A assisted-R D. Requirements: session, CSRF, scope, key.
- Entities: Encounter, TriageAssessment, SymptomFinding, TriageRuleVersion, ConsentRecord, AuditLog.
- Input and checks: id:new assessment UUID, expected_revision:int, answers:1–50 objects with question_id:string, finding_id?:uuid, value:allowed assertion or duration. Require current unanswered question and matching finding. Persist complete child, retain pending confirmation.
- Success: 201. Example failure: 409 ASSESSMENT_SUPERSEDED.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000005",
      "expected_revision": 1,
      "answers": [
        {
          "question_id": "presence_1",
          "finding_id": "00000000-0000-4000-8000-000000000008",
          "value": "PRESENT"
        }
      ]
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000005",
      "encounter_id": "00000000-0000-4000-8000-000000000003",
      "revision": 2,
      "parent_assessment_id": "00000000-0000-4000-8000-000000000004",
      "input_mode": "TEXT",
      "input_basis": "EXTRACTED",
      "language": {
        "requested": "hi-IN",
        "detected": "hi-IN",
        "route": "LOCAL_NLP"
      },
      "engine_level": "GREEN",
      "effective_level": "GREEN",
      "reason_codes": [
        "SYMPTOM_MATCH"
      ],
      "findings": [
        {
          "id": "00000000-0000-4000-8000-000000000035",
          "concept_code": "cough",
          "concept_type": "SYMPTOM",
          "assertion": "PRESENT",
          "source": "PATIENT",
          "duration": null,
          "confidence": null,
          "sequence": 1
        }
      ],
      "needs_clarification": true,
      "questions": [
        {
          "question_id": "duration_1",
          "finding_id": "00000000-0000-4000-8000-000000000008",
          "type": "DURATION",
          "prompt": "How long has the cough lasted?"
        }
      ],
      "confirmation_status": "PENDING",
      "read_back": null,
      "rules": {
        "version": "draft-0.1.0",
        "status": "DRAFT",
        "doctor_validated": false
      },
      "clinical_review_required": true,
      "assessed_at": "2026-12-31T04:30:00Z"
    }
  },
  "error": {
    "status": 409,
    "body": {
      "error": {
        "code": "ASSESSMENT_SUPERSEDED",
        "message": "Review the latest assessment.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000520"
    }
  }
}
```

### P3-08 · Record read-back decision

**POST** `/api/v1/assessments/{assessment_id}/confirmations/`

- Client: Both. Access: P supervised-A assisted-R D. Requirements: session, CSRF, scope, key.
- Entities: Encounter, TriageAssessment, SymptomFinding, AssessmentConfirmation, ConsentRecord, TriageRuleVersion, AuditLog.
- Input and checks: id:uuid, expected_revision:int, decision:enum, confirmation_method:enum, confirmed_by:PATIENT/GUARDIAN, language_code:tag, result_assessment_id?:uuid, corrections?:array. Apply decision rules below atomically.
- Success: 201. Example failure: 409 ASSESSMENT_ALREADY_CONFIRMED.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000013",
      "expected_revision": 1,
      "decision": "CONFIRMED",
      "confirmation_method": "TAP",
      "confirmed_by": "PATIENT",
      "language_code": "hi-IN",
      "result_assessment_id": "00000000-0000-4000-8000-000000000005"
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000013",
      "assessment_id": "00000000-0000-4000-8000-000000000004",
      "decision": "CONFIRMED",
      "confirmed_at": "2026-12-31T04:30:00Z",
      "result_assessment": {
        "id": "00000000-0000-4000-8000-000000000005",
        "encounter_id": "00000000-0000-4000-8000-000000000003",
        "revision": 2,
        "parent_assessment_id": "00000000-0000-4000-8000-000000000004",
        "input_mode": "TEXT",
        "input_basis": "PATIENT_CONFIRMED",
        "language": {
          "requested": "hi-IN",
          "detected": "hi-IN",
          "route": "LOCAL_NLP"
        },
        "engine_level": "YELLOW",
        "effective_level": "YELLOW",
        "reason_codes": [
          "DURATION_THRESHOLD"
        ],
        "findings": [
          {
            "id": "00000000-0000-4000-8000-000000000035",
            "concept_code": "cough",
            "concept_type": "SYMPTOM",
            "assertion": "PRESENT",
            "source": "PATIENT",
            "duration": {
              "value": "3",
              "unit": "DAYS"
            },
            "confidence": null,
            "sequence": 1
          }
        ],
        "needs_clarification": false,
        "questions": [],
        "confirmation_status": "CONFIRMED",
        "read_back": {
          "language_code": "hi-IN",
          "text": "तीन दिन से खांसी है। क्या यह सही है?"
        },
        "rules": {
          "version": "draft-0.1.0",
          "status": "DRAFT",
          "doctor_validated": false
        },
        "clinical_review_required": true,
        "assessed_at": "2026-12-31T04:30:00Z"
      }
    }
  },
  "error": {
    "status": 409,
    "body": {
      "error": {
        "code": "ASSESSMENT_ALREADY_CONFIRMED",
        "message": "A final decision already exists.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000521"
    }
  }
}
```

### P3-09 · Record a clinical priority change

**POST** `/api/v1/assessments/{assessment_id}/overrides/`

- Client: React. Access: D. Requirements: session, CSRF, scope, key.
- Entities: ClinicalOverride, TriageAssessment, StaffMembership, Encounter, AuditLog.
- Input and checks: id:uuid, new_level:GREEN/YELLOW/RED, reason:nonblank string(1000), expected_assessment_revision:int, expected_override_revision:int, previous_override_id:uuid or null. Lock encounter then assessment. First override uses zero and null. Match predecessor and current level, require a change. Infer doctor from membership.
- Success: 201. Example failure: 409 CLINICAL_OVERRIDE_CONFLICT.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000009",
      "new_level": "RED",
      "reason": "Synthetic review exercise",
      "expected_assessment_revision": 2,
      "expected_override_revision": 0,
      "previous_override_id": null
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000009",
      "assessment_id": "00000000-0000-4000-8000-000000000005",
      "revision": 1,
      "previous_level": "YELLOW",
      "new_level": "RED",
      "engine_level": "YELLOW",
      "effective_level": "RED",
      "overridden_at": "2026-12-31T04:30:00Z",
      "rules": {
        "version": "draft-0.1.0",
        "status": "DRAFT",
        "doctor_validated": false
      }
    }
  },
  "error": {
    "status": 409,
    "body": {
      "error": {
        "code": "CLINICAL_OVERRIDE_CONFLICT",
        "message": "Review the latest clinical decision.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000522"
    }
  }
}
```

### P3-10 · Speak permitted findings

**POST** `/api/v1/assessments/{assessment_id}/read-back/`

- Client: Both. Access: P supervised-A assisted-R D. Requirements: session, CSRF, scope.
- Entities: TriageAssessment, SymptomFinding, ConsentRecord, TriageRuleVersion, AuditLog.
- Input and checks: language_code:tag, speed?:NORMAL/SLOW, format?:WAV. Regenerate approved localized wording from the pinned findings, including denial and uncertainty. No arbitrary text. Transient operation. Return audio/wav or JSON error.
- Success: 200. Example failure: 422 READ_BACK_LANGUAGE_UNAVAILABLE.

```json
{
  "request": {
    "body": {
      "language_code": "hi-IN",
      "speed": "SLOW",
      "format": "WAV"
    }
  },
  "response": {
    "status": 200,
    "body": null,
    "media_type": "audio/wav"
  },
  "error": {
    "status": 422,
    "body": {
      "error": {
        "code": "READ_BACK_LANGUAGE_UNAVAILABLE",
        "message": "Use visual or assisted confirmation.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000523"
    }
  }
}
```
