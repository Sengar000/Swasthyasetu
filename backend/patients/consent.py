"""Append consent decisions under the patient lock, inside the caller's receipt transaction."""
from uuid import uuid4

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from audit.models import AuditLog
from facilities.models import StaffMembership
from .models import ConsentRecord, Patient


@transaction.atomic
def append_decision(*, patient, actor, membership, request_id, purpose, decision,
                    expected_revision, previous_record_id, consent_method, policy_version,
                    language_code, given_by="PATIENT", representative_name=None,
                    uncertain_time=False, review=False, record_id=None, expires_at=None):
    """Caller verifies respondent, policy and action permissions before recording."""
    patient = Patient.objects.select_for_update().get(pk=patient.pk)
    if not actor.is_active or not patient.facility.is_active:
        raise PermissionDenied
    if membership is None:
        if patient.user_id != actor.pk:
            raise PermissionDenied
    else:
        membership = StaffMembership.objects.get(pk=membership.pk)
        if (membership.user_id != actor.pk or membership.facility_id != patient.facility_id
                or not membership.is_current()):
            raise PermissionDenied

    latest = ConsentRecord.objects.filter(patient=patient, purpose=purpose).order_by("-revision").first()
    revision = latest.revision if latest else 0
    stale = (expected_revision != revision or previous_record_id != (latest.pk if latest else None))
    held = bool(latest and latest.review_pending)
    if review:
        if not membership or not actor.has_perm("patients.review_consent"):
            raise PermissionDenied
        if not held or stale or uncertain_time or decision != "WITHDRAWN":
            raise ValidationError("Review must confirm the current withdrawal.")
    elif decision != "WITHDRAWN" and (held or stale or uncertain_time):
        raise ValidationError("Consent review required.", code="CONSENT_REVISION_CONFLICT")

    pending = not review and (held or stale or uncertain_time)
    record = ConsentRecord(
        id=record_id or uuid4(),
        patient=patient, facility=patient.facility, created_by=actor, purpose=purpose,
        decision=decision, consent_method=consent_method, policy_version=policy_version,
        language_code=language_code, given_by=given_by, representative_name=representative_name,
        effective_at=timezone.now(), expires_at=None if decision == "WITHDRAWN" else expires_at,
        previous_record=latest, revision=revision + 1, review_pending=pending,
    )
    action = "CONSENT_" + decision
    if pending:
        action = "CONSENT_REVIEW_REQUIRED"
    elif review:
        action = "CONSENT_REVIEWED"
    AuditLog.objects.create(
        facility=patient.facility, actor_user=actor, actor_membership=membership,
        action=action, entity_type="ConsentRecord", entity_id=str(record.pk), request_id=request_id,
        metadata={"expected_revision": expected_revision,
                  "submitted_predecessor": str(previous_record_id) if previous_record_id else None},
    )
    # The database checks for a matching review event before releasing a hold.
    # A failed insert rolls the event back with the rest of this transaction.
    record.save(force_insert=True)
    return record, 202 if pending else 201
