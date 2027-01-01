"""Facility scope and transaction helpers shared by patient and visit APIs."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils.crypto import salted_hmac
from rest_framework import exceptions

from audit.models import AuditLog
from audit.receipts import record_once
from facilities.access import active_memberships, allows_intake, linked_patients
from facilities.views import identifier
from swasthyasetu.api import ContractView, Problem
from .models import ConsentRecord, Patient

CARE = "CARE_REGISTRATION"


def require_care(patient):
    if not ConsentRecord.permits(patient, CARE):
        latest = patient_decisions(patient).filter(purpose=CARE).order_by("-revision").first()
        code = "CONSENT_REVIEW_PENDING" if latest and latest.review_pending else "CONSENT_REQUIRED"
        raise Problem(403, code, "Check care permission.")


def patient_decisions(patient):
    return ConsentRecord.objects.filter(patient=patient, facility_id=patient.facility_id)


class ScopedView(ContractView):
    staff_only = False
    admin_permissions = {}

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        facility = identifier(request.headers.get("X-Facility-ID"))
        member = request.headers.get("X-Membership-ID")
        self.member = None
        if member is not None:
            self.member = active_memberships(request.user).filter(
                pk=identifier(member), facility_id=facility).select_related("facility").first()
            if not self.member:
                raise exceptions.NotFound()
            request.acting_membership = self.member
            if not allows_intake(self.member, self.admin_permissions.get(request.method)):
                raise exceptions.PermissionDenied()
            self.facility = self.member.facility
            self.patients = Patient.objects.filter(facility_id=facility, is_active=True,
                                                   archived_at__isnull=True)
        else:
            self.patients = linked_patients(request.user).filter(facility_id=facility)
            own = self.patients.first()
            if not own:
                if active_memberships(request.user).filter(facility_id=facility).exists():
                    raise exceptions.ValidationError()
                raise exceptions.NotFound()
            if self.staff_only:
                raise exceptions.PermissionDenied()
            self.facility = own.facility

    def recheck_staff(self, *, lock=False):
        # Scope selection can precede a wait on a patient or facility lock.
        if self.member is None:
            return
        members = active_memberships(self.request.user).filter(
            pk=self.member.pk, facility=self.facility
        ).select_related("facility", "user")
        if lock:
            # Always lock the patient first, including on registration replay.
            members = members.select_for_update(of=("self",), no_key=True)
        current = members.first()
        if not current:
            raise exceptions.NotFound()
        if not allows_intake(current, self.admin_permissions.get(self.request.method)):
            raise exceptions.PermissionDenied()
        self.member = current

    def patient(self, pk, *, care=True):
        # Call within atomic: serialize writes and permission checks with withdrawals.
        patient = self.patients.select_for_update(of=("self",)).filter(pk=pk).first()
        if not patient:
            raise exceptions.NotFound()
        self.recheck_staff(lock=True)
        if care:
            require_care(patient)
        return patient

    def event(self, action, entity, **metadata):
        AuditLog.objects.create(
            actor_user=self.request.user, actor_membership=self.member, facility=self.facility,
            action=action, entity_type=entity._meta.object_name, entity_id=str(entity.pk),
            request_id=self.request.request_id, metadata=metadata,
        )

    def body(self, schema):
        serializer = schema(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def once(self, write, target, precondition=None):
        request = self.request
        key = identifier(request.headers.get("Idempotency-Key"))
        if key in (target, request.request_id):
            raise exceptions.ValidationError()
        secret = salted_hmac("patients.receipt", "v1", algorithm="sha256").digest()
        try:
            receipt, replay = record_once(
                facility=self.facility, actor=request.user, membership=self.member,
                operation_id=key, request_id=request.request_id, method=request.method,
                path=request.path, payload=request.data, keys={"v1": secret}, key_version="v1",
                preconditions=precondition, write=write,
            )
        except ValidationError as error:
            code = getattr(error, "code", None)
            if code in ("IDEMPOTENCY_KEY_REUSED", "CONSENT_REVISION_CONFLICT"):
                raise Problem(409, code, "Review the previous operation.") from None
            raise exceptions.ValidationError() from None
        except IntegrityError as error:
            if getattr(error.__cause__, "pgcode", None) == "23505":
                raise Problem(409, "RECORD_ID_CONFLICT", "Check the record identifier.") from None
            raise
        if replay:
            self.event("RECEIPT_VIEWED", receipt)
        return receipt.result_status
