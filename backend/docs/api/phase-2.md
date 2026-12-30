# Phase 2 · Core services

[Overview](README.md) · [Authentication and role codes](authentication.md) · [Headers, shared errors and retries](standards.md) · [Full examples](fixtures/phase-2.json) · [Variants](fixtures/variants.json)

Each operation inherits applicable shared errors. Examples show request body or GET query, success and one full error. Null query means no parameters. Audio markers are transport annotations only. All scoped actions also verify User, Facility and applicable StaffMembership or patient link.

## Profile and visit rules

Optional profile fields: date_of_birth:date, estimated_age:{value:nonnegative integer,unit:DAYS/WEEKS/MONTHS/YEARS,recorded_on:date}, sex:approved enum default UNKNOWN, phone:string(16), village:string(120), preferred_language:tag(35), guardian_name:string(150), guardian_phone:string(16). Full name required on creation. DOB and complete estimate mutually exclusive, allow neither. Reject future DOB and estimate dates. Phone is optional and nonunique. Store the estimate in estimated_age_value, estimated_age_unit and age_recorded_on. Map visit age_snapshot to age_value, age_unit and age_source. Account linkage and masked search fields are computed. No service area until Phase 5. After authorized search a reviewer may resubmit P2-08 with duplicate_review {decision:DISTINCT_PERSON,reason_code:SHARED_FAMILY_DETAILS} and fresh key. Audit exception, never infer identity from matching names or phone.

## Consent input and withdrawal safety

P2-12 requires id:uuid, purpose, decision (GRANTED/DECLINED/WITHDRAWN), consent_method (TAP/VERBAL_ATTESTATION/ASSISTED_CONFIRMATION/GUARDIAN_CONFIRMATION), policy_version:string(30), language_code:tag(35), given_by:PATIENT/GUARDIAN, representative_name:string(150) for guardian, expected_revision:integer and previous_record_id:uuid or null. First uses 0 and null. P2-08 embeds only decision GRANTED, method, policy, language and respondent fields. Server assigns its consent UUID, CARE_REGISTRATION and revision 1. Server determines effective_at. Reject unapproved policies and unverified representation. Refusal never gates emergency help.

Purposes CARE_REGISTRATION, VOICE_PROCESSING, AI_ASSISTANCE, REFERRAL_SHARING and FOLLOW_UP_CONTACT are independent. Effective is derived, not a stored grant flag. Recheck latest unexpired authority under patient lock, including before provider dispatch and committing late results. No stale grant may override withdrawal.

A verified stale withdrawal returns **202**, appending WITHDRAWN against the actual latest revision with review_pending=true. Immediately suspend that purpose including queued work, rerouting, reads for that processing and result persistence. Preserve other purposes and emergency access. Audit, hold and receipt commit together. For offline review apply the hold before deferring. A designated reviewer uses a restricted administrative workflow to append a reviewed WITHDRAWN successor under lock. Never clear through expiry or a grant. Only a separate fresh grant after resolution can restore permission. See [schema](../database-design.md) and [held example](fixtures/variants.json).

## Accountability

Record LOGIN_SUCCESS, LOGIN_FAILURE, LOGOUT, ACCESS_DENIED, PATIENT_SEARCHED, PATIENT_VIEWED, PATIENT_CREATED, PATIENT_UPDATED, DUPLICATE_REVIEWED, CONSENT_GRANTED, CONSENT_DECLINED, CONSENT_WITHDRAWN, CONSENT_REVIEW_REQUIRED, ENCOUNTER_CREATED and sensitive reads. Later phases add assessment, confirmation, override, referral, queue, alert and sync events. Use AuditLog actor, membership, facility, entity, outcome, timestamp and request_id. Commit successful writes and audit together. Preserve denials outside rolled-back transactions. Allowlist changed field names and IDs only. Never store search terms, profiles, secrets, consultation content, audio or transcripts. No public audit CRUD.

## Operations

### P2-01 · Start CSRF protection

**GET** `/api/v1/auth/csrf/`

- Client: Both. Access: Public. Requirements: public.
- Entities: Django CSRF.
- Input and checks: No body. Issue cookie and masked token. Never cache.
- Success: 200. Example failure: 429 RATE_LIMITED.

```json
{
  "request": {
    "query": null
  },
  "response": {
    "status": 200,
    "body": {
      "csrf_token": "<mock-only>"
    }
  },
  "error": {
    "status": 429,
    "body": {
      "error": {
        "code": "RATE_LIMITED",
        "message": "Wait before requesting another token.",
        "fields": {},
        "retryable": true
      },
      "request_id": "00000000-0000-4000-8000-000000000500"
    }
  }
}
```

### P2-02 · Sign in

**POST** `/api/v1/auth/login/`

- Client: Both. Access: Public + CSRF. Requirements: public, CSRF.
- Entities: User, Session, AuditLog.
- Input and checks: username:string(150), password:write-only string. Verify active account, rotate session and CSRF, audit without credentials. No role selection.
- Success: 200. Example failure: 401 INVALID_CREDENTIALS.

```json
{
  "request": {
    "body": {
      "username": "demo_reception",
      "password": "<placeholder>"
    }
  },
  "response": {
    "status": 200,
    "body": {
      "authenticated": true,
      "user": {
        "id": 12,
        "display_name": "Demo Reception"
      },
      "csrf_token": "<rotated-mock>",
      "expires_at": "2026-12-31T05:00:00Z"
    }
  },
  "error": {
    "status": 401,
    "body": {
      "error": {
        "code": "INVALID_CREDENTIALS",
        "message": "Check login details.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000501"
    }
  }
}
```

### P2-03 · Restore user context

**GET** `/api/v1/auth/me/`

- Client: Both. Access: Session. Requirements: session.
- Entities: User, StaffMembership, Patient, Facility, AuditLog.
- Input and checks: No body. Return active memberships, own verified patient links and context-specific capabilities only. Never union privileges across facilities.
- Success: 200. Example failure: 401 SESSION_EXPIRED.

```json
{
  "request": {
    "query": null
  },
  "response": {
    "status": 200,
    "body": {
      "user": {
        "id": 12,
        "display_name": "Demo Reception"
      },
      "memberships": [
        {
          "id": "00000000-0000-4000-8000-000000000006",
          "facility_id": "00000000-0000-4000-8000-000000000001",
          "role": "RECEPTIONIST",
          "is_active": true,
          "valid_from": "2026-12-01",
          "valid_until": null,
          "capabilities": [
            "patient.search",
            "patient.register"
          ]
        }
      ],
      "linked_patients": []
    }
  },
  "error": {
    "status": 401,
    "body": {
      "error": {
        "code": "SESSION_EXPIRED",
        "message": "Sign in again.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000502"
    }
  }
}
```

### P2-04 · End session

**POST** `/api/v1/auth/logout/`

- Client: Both. Access: Session. Requirements: session, CSRF.
- Entities: Session, AuditLog.
- Input and checks: Empty object. Invalidate server session and expire cookies. Clear active display even if already expired.
- Success: 204. Example failure: 403 CSRF_FAILED.

```json
{
  "request": {
    "body": {}
  },
  "response": {
    "status": 204,
    "body": null
  },
  "error": {
    "status": 403,
    "body": {
      "error": {
        "code": "CSRF_FAILED",
        "message": "Refresh session verification.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000503"
    }
  }
}
```

### P2-05 · Select working facility

**GET** `/api/v1/facilities/`

- Client: Both. Access: Session. Requirements: session.
- Entities: Facility, StaffMembership, Patient, AuditLog.
- Input and checks: Query facility_type?:SUB_CENTRE/PHC/CHC/DISTRICT_HOSPITAL/HOSPITAL and pagination. Only active authorized or patient-linked sites.
- Success: 200. Example failure: 400 INVALID_FACILITY_TYPE.

```json
{
  "request": {
    "query": {
      "facility_type": "PHC"
    }
  },
  "response": {
    "status": 200,
    "body": {
      "results": [
        {
          "id": "00000000-0000-4000-8000-000000000001",
          "name": "Synthetic PHC",
          "code": "TEST-01",
          "facility_type": "PHC",
          "district": "Demo District",
          "state": "Demo State",
          "is_active": true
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
    "status": 400,
    "body": {
      "error": {
        "code": "INVALID_FACILITY_TYPE",
        "message": "Choose a supported facility type.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000504"
    }
  }
}
```

### P2-06 · List staff

**GET** `/api/v1/facilities/{facility_id}/memberships/`

- Client: React. Access: FA, explicitly scoped SA. Requirements: session, scope.
- Entities: User, Facility, StaffMembership, AuditLog.
- Input and checks: Query role?:staff enum, is_active?:boolean and pagination. Path and selected facility must agree. Exclude private registration and account details.
- Success: 200. Example failure: 403 MEMBERSHIP_ACCESS_DENIED.

```json
{
  "request": {
    "query": {
      "role": "RECEPTIONIST"
    }
  },
  "response": {
    "status": 200,
    "body": {
      "results": [
        {
          "id": "00000000-0000-4000-8000-000000000006",
          "facility_id": "00000000-0000-4000-8000-000000000001",
          "role": "RECEPTIONIST",
          "is_active": true,
          "valid_from": "2026-12-01",
          "valid_until": null,
          "display_name": "Demo Reception"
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
        "code": "MEMBERSHIP_ACCESS_DENIED",
        "message": "Staff directory access denied.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000505"
    }
  }
}
```

### P2-07 · Check for possible duplicates

**POST** `/api/v1/patients/search/`

- Client: React, assisted Flutter. Access: R D supervised-A restricted-FA. Requirements: session, CSRF, scope.
- Entities: Patient, Facility, StaffMembership, AuditLog.
- Input and checks: patient_number?:string(30), phone?:string(16), full_name?:string(150), date_of_birth?:date, village?:string(120), page?:int. Require exact number, complete phone or name plus DOB or village. Ten masked results per page. No broad search or automatic merge. Read only.
- Success: 200. Example failure: 400 SEARCH_TOO_BROAD.

```json
{
  "request": {
    "body": {
      "full_name": "Synthetic Patient A",
      "village": "Test Village"
    }
  },
  "response": {
    "status": 200,
    "body": {
      "results": [
        {
          "id": "00000000-0000-4000-8000-000000000002",
          "full_name": "Synthetic Patient A",
          "patient_number": "TEST-01-0001",
          "phone_masked": null,
          "match_type": "POSSIBLE"
        }
      ],
      "pagination": {
        "page": 1,
        "page_size": 10,
        "has_next": false,
        "has_previous": false
      }
    }
  },
  "error": {
    "status": 400,
    "body": {
      "error": {
        "code": "SEARCH_TOO_BROAD",
        "message": "Add a qualifying search field.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000506"
    }
  }
}
```

### P2-08 · Register without mandatory account or phone

**POST** `/api/v1/patients/`

- Client: React, assisted Flutter. Access: R D supervised-A restricted-FA. Requirements: session, CSRF, scope, key.
- Entities: Patient, Facility, ConsentRecord, StaffMembership, AuditLog.
- Input and checks: id:uuid, full_name:string(150), registration_consent:initial grant, duplicate_review?:object and optional profile fields below. Validate duplicates under facility scope. Allocate local patient number server-side and commit grant with patient. Never accept user_id.
- Success: 201. Example failure: 409 DUPLICATE_REVIEW_REQUIRED.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000002",
      "full_name": "Synthetic Patient A",
      "phone": null,
      "village": "Test Village",
      "date_of_birth": "1995-06-15",
      "preferred_language": "hi-IN",
      "sex": "UNKNOWN",
      "registration_consent": {
        "decision": "GRANTED",
        "policy_version": "demo-1",
        "given_by": "PATIENT",
        "language_code": "hi-IN",
        "consent_method": "ASSISTED_CONFIRMATION"
      }
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000002",
      "facility_id": "00000000-0000-4000-8000-000000000001",
      "patient_number": "TEST-01-0001",
      "full_name": "Synthetic Patient A",
      "phone": null,
      "village": "Test Village",
      "date_of_birth": "1995-06-15",
      "preferred_language": "hi-IN",
      "sex": "UNKNOWN",
      "account_linked": false,
      "version": 1,
      "updated_at": "2026-12-31T04:30:00Z",
      "registration_consent_id": "00000000-0000-4000-8000-000000000007"
    }
  },
  "error": {
    "status": 409,
    "body": {
      "error": {
        "code": "DUPLICATE_REVIEW_REQUIRED",
        "message": "Review possible matches through authorized search.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000507"
    }
  }
}
```

### P2-09 · Retrieve permitted profile

**GET** `/api/v1/patients/{patient_id}/`

- Client: Both. Access: P supervised-A R D restricted-FA. Requirements: session, scope.
- Entities: Patient, Facility, StaffMembership, AuditLog.
- Input and checks: No body. Return role-filtered demographics and ETag, no chart or complaint expansion.
- Success: 200. Example failure: 404 RESOURCE_NOT_FOUND.

```json
{
  "request": {
    "query": null
  },
  "response": {
    "status": 200,
    "body": {
      "id": "00000000-0000-4000-8000-000000000002",
      "facility_id": "00000000-0000-4000-8000-000000000001",
      "patient_number": "TEST-01-0001",
      "full_name": "Synthetic Patient A",
      "phone": null,
      "village": "Test Village",
      "date_of_birth": "1995-06-15",
      "preferred_language": "hi-IN",
      "sex": "UNKNOWN",
      "account_linked": false,
      "version": 1,
      "updated_at": "2026-12-31T04:30:00Z"
    },
    "etag": "\"1\""
  },
  "error": {
    "status": 404,
    "body": {
      "error": {
        "code": "RESOURCE_NOT_FOUND",
        "message": "Patient unavailable.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000508"
    }
  }
}
```

### P2-10 · Correct demographics

**PATCH** `/api/v1/patients/{patient_id}/`

- Client: Both. Access: P R D restricted-FA. Requirements: session, CSRF, scope, key, If-Match.
- Entities: Patient, AuditLog.
- Input and checks: Nonempty partial profile with If-Match. P may edit phone and preferred_language only. Require identity review for staff changes. Preserve encounter snapshots and increment version. Return new ETag.
- Success: 200. Example failure: 412 VERSION_CONFLICT.

```json
{
  "request": {
    "body": {
      "preferred_language": "mr-IN"
    },
    "if_match": "\"1\""
  },
  "response": {
    "status": 200,
    "body": {
      "id": "00000000-0000-4000-8000-000000000002",
      "facility_id": "00000000-0000-4000-8000-000000000001",
      "patient_number": "TEST-01-0001",
      "full_name": "Synthetic Patient A",
      "phone": null,
      "village": "Test Village",
      "date_of_birth": "1995-06-15",
      "preferred_language": "mr-IN",
      "sex": "UNKNOWN",
      "account_linked": false,
      "version": 2,
      "updated_at": "2026-12-31T04:30:00Z"
    },
    "etag": "\"2\""
  },
  "error": {
    "status": 412,
    "body": {
      "error": {
        "code": "VERSION_CONFLICT",
        "message": "Reload the patient profile.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000509"
    }
  }
}
```

### P2-11 · Check effective decisions

**GET** `/api/v1/patients/{patient_id}/consents/`

- Client: Both. Access: P supervised-A R D. Requirements: session, scope.
- Entities: Patient, ConsentRecord, AuditLog.
- Input and checks: Query purpose?:purpose, history?:bool=false. Latest per purpose by default. Authorized history paginated by descending revision. Missing, expired, held, declined or withdrawn permission is ineffective.
- Success: 200. Example failure: 400 INVALID_CONSENT_PURPOSE.

```json
{
  "request": {
    "query": {
      "purpose": "VOICE_PROCESSING",
      "history": false
    }
  },
  "response": {
    "status": 200,
    "body": {
      "results": [
        {
          "id": "00000000-0000-4000-8000-000000000010",
          "purpose": "VOICE_PROCESSING",
          "decision": "GRANTED",
          "policy_version": "demo-1",
          "given_by": "PATIENT",
          "language_code": "hi-IN",
          "consent_method": "ASSISTED_CONFIRMATION",
          "revision": 1,
          "review_pending": false,
          "effective": true,
          "effective_at": "2026-12-31T04:30:00Z",
          "expires_at": null
        }
      ]
    }
  },
  "error": {
    "status": 400,
    "body": {
      "error": {
        "code": "INVALID_CONSENT_PURPOSE",
        "message": "Select a supported purpose.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000510"
    }
  }
}
```

### P2-12 · Record or withdraw consent

**POST** `/api/v1/patients/{patient_id}/consents/`

- Client: Both. Access: P supervised-A R D. Requirements: session, CSRF, scope, key.
- Entities: Patient, ConsentRecord, StaffMembership, AuditLog.
- Input and checks: Consent input below. Lock patient, check predecessor under lock and append only. Never reject a verified stale withdrawal as an ordinary conflict. Return 202 for held withdrawals.
- Success: 201. Example failure: 409 CONSENT_REVISION_CONFLICT.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000012",
      "purpose": "VOICE_PROCESSING",
      "decision": "WITHDRAWN",
      "policy_version": "demo-1",
      "given_by": "PATIENT",
      "language_code": "hi-IN",
      "consent_method": "ASSISTED_CONFIRMATION",
      "previous_record_id": "00000000-0000-4000-8000-000000000010",
      "expected_revision": 1
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000012",
      "purpose": "VOICE_PROCESSING",
      "decision": "WITHDRAWN",
      "policy_version": "demo-1",
      "given_by": "PATIENT",
      "language_code": "hi-IN",
      "consent_method": "ASSISTED_CONFIRMATION",
      "revision": 2,
      "review_pending": false,
      "effective": false,
      "effective_at": "2026-12-31T04:30:00Z",
      "expires_at": null,
      "previous_record_id": "00000000-0000-4000-8000-000000000010"
    }
  },
  "error": {
    "status": 409,
    "body": {
      "error": {
        "code": "CONSENT_REVISION_CONFLICT",
        "message": "Review the latest decision before granting.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000511"
    }
  }
}
```

### P2-13 · Open a visit

**POST** `/api/v1/encounters/`

- Client: Both. Access: P supervised-A R D. Requirements: session, CSRF, scope, key.
- Entities: Patient, Encounter, ConsentRecord, StaffMembership, AuditLog.
- Input and checks: id:uuid, patient_id:uuid, encounter_type:OPD/REMOTE, registration_mode:SELF/ASHA_ASSISTED/STAFF_ASSISTED. Check active patient and care permission. Infer assistant from membership and snapshot age from profile or return null. Flag possible open duplicate. No token. Other visit types reserved for later workflows.
- Success: 201. Example failure: 409 ENCOUNTER_REVIEW_REQUIRED.

```json
{
  "request": {
    "body": {
      "id": "00000000-0000-4000-8000-000000000003",
      "patient_id": "00000000-0000-4000-8000-000000000002",
      "encounter_type": "OPD",
      "registration_mode": "STAFF_ASSISTED"
    }
  },
  "response": {
    "status": 201,
    "body": {
      "id": "00000000-0000-4000-8000-000000000003",
      "patient_id": "00000000-0000-4000-8000-000000000002",
      "encounter_type": "OPD",
      "registration_mode": "STAFF_ASSISTED",
      "status": "OPEN",
      "age_snapshot": {
        "value": 31,
        "unit": "YEARS",
        "source": "DATE_OF_BIRTH"
      },
      "version": 1,
      "opened_at": "2026-12-31T04:30:00Z",
      "closed_at": null
    }
  },
  "error": {
    "status": 409,
    "body": {
      "error": {
        "code": "ENCOUNTER_REVIEW_REQUIRED",
        "message": "Check the existing open visit.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000512"
    }
  }
}
```

### P2-14 · Restore visit status

**GET** `/api/v1/encounters/{encounter_id}/`

- Client: Both. Access: P supervised-A R D. Requirements: session, scope.
- Entities: Encounter, Patient, AuditLog.
- Input and checks: No body. Return version, ETag and computed actions for this role and current state. No direct status edits. Closed encounters reject ordinary assessment writes.
- Success: 200. Example failure: 404 RESOURCE_NOT_FOUND.

```json
{
  "request": {
    "query": null
  },
  "response": {
    "status": 200,
    "body": {
      "id": "00000000-0000-4000-8000-000000000003",
      "patient_id": "00000000-0000-4000-8000-000000000002",
      "encounter_type": "OPD",
      "registration_mode": "STAFF_ASSISTED",
      "status": "OPEN",
      "age_snapshot": {
        "value": 31,
        "unit": "YEARS",
        "source": "DATE_OF_BIRTH"
      },
      "version": 1,
      "opened_at": "2026-12-31T04:30:00Z",
      "closed_at": null,
      "available_actions": [
        "VIEW_CONSENTS"
      ]
    },
    "etag": "\"1\""
  },
  "error": {
    "status": 404,
    "body": {
      "error": {
        "code": "RESOURCE_NOT_FOUND",
        "message": "Visit unavailable.",
        "fields": {},
        "retryable": false
      },
      "request_id": "00000000-0000-4000-8000-000000000513"
    }
  }
}
```
