"""Synthetic Phase 2 PostgreSQL integration tests."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from secrets import token_bytes
from threading import Barrier
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, connections, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from audit.models import AuditLog
from audit.receipts import record_once
from facilities.models import Facility, StaffMembership
from .consent import append_decision
from .models import ConsentRecord, Encounter, Patient


class CoreModelsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="synthetic_staff")
        self.other = get_user_model().objects.create_user(username="synthetic_other")
        self.site = self.facility("A")
        self.second = self.facility("B")
        self.staff = StaffMembership.objects.create(user=self.user, facility=self.site, role="DOCTOR")
        self.patient = Patient.objects.create(full_name="Synthetic A", facility=self.site, created_by=self.user)
        self.decision = dict(patient=self.patient, actor=self.user, membership=self.staff,
                             purpose="VOICE_PROCESSING", expected_revision=0, previous_record_id=None,
                             consent_method="TAP", policy_version="demo", language_code="hi-IN")
        self.operation = dict(facility=self.site, actor=self.user, membership=self.staff,
                              operation_id=uuid4(), method="POST", path="/synthetic/",
                              keys={"demo": token_bytes(32)}, key_version="demo", payload={"demo": True})

    def facility(self, code, **fields):
        return Facility.objects.create(code=code, name="Synthetic", facility_type="PHC",
                                       district="Demo", state="Demo", **fields)

    def rejected(self, fn, **kwargs):
        with self.assertRaises(IntegrityError), transaction.atomic():
            fn(**kwargs)

    def test_facility_constraints(self):
        for fields in ({"latitude": 0}, {"latitude": 91, "longitude": 0}, {"longitude": 181, "latitude": 0},
                       {"pincode": "12345X"}, {"pincode": "123"}, {"code": "A"}, {"code": " "}):
            self.rejected(self.facility, **{"code": "C", **fields})

    def test_membership_dates_role_and_immutable_identity(self):
        fields = dict(user=self.user, facility=self.site, role="DOCTOR")
        for extra in ({}, {"role": "INVALID"}, {"role": "ASHA", "valid_until": timezone.localdate()-timedelta(days=1)}):
            self.rejected(StaffMembership.objects.create, **{**fields, **extra})
        self.assertTrue(self.staff.is_current())
        self.rejected(StaffMembership.objects.filter(pk=self.staff.pk).update, role="CMO")
        self.staff.is_active = False
        self.staff.save()
        self.assertFalse(self.staff.is_current())
        self.assertEqual(self.staff.version, 2)

    def test_patient_optional_identity_and_facility_uniqueness(self):
        self.assertIsNone(self.patient.user_id)
        self.assertIsNone(self.patient.phone)
        self.assertEqual(self.patient.pk.version, 4)
        fields = dict(facility=self.site, created_by=self.user, full_name="Synthetic B",
                      patient_number="D1", user=self.other, phone="0000000000")
        Patient.objects.create(**fields)
        self.rejected(Patient.objects.create, **{**fields, "user": None})
        self.rejected(Patient.objects.create, **{**fields, "patient_number": None})
        Patient.objects.create(**{**fields, "facility": self.second})
        Patient.objects.create(**{**fields, "patient_number": None, "user": None})

    def test_partial_negative_and_future_ages(self):
        today = timezone.localdate()
        age = dict(estimated_age_value=2, estimated_age_unit="DAYS", age_recorded_on=today)
        query = Patient.objects.filter(pk=self.patient.pk)
        for invalid in ({"estimated_age_value": 3}, {**age, "estimated_age_unit": "MINUTES"},
                        {**age, "estimated_age_value": -1}, {**age, "date_of_birth": today},
                        {"date_of_birth": today+timedelta(days=1)}, {**age, "age_recorded_on": today+timedelta(days=1)}):
            self.rejected(query.update, **invalid)
        query.update(**age)
        self.assertEqual(query.get().version, 2)

    def test_encounter_scope_age_and_state(self):
        visit = dict(patient=self.patient, facility=self.site, created_by=self.user)
        outsider = StaffMembership.objects.create(user=self.other, facility=self.second, role="ASHA")
        for bad in ({"facility": self.second}, {"assisted_by": outsider}, {"age_unit": "YEARS"},
                    {"age_value": -1, "age_unit": "MONTHS"}, {"status": "BAD"},
                    {"registration_mode": "BAD"}, {"encounter_type": "BAD"},
                    {"closed_at": timezone.now()-timedelta(days=1)}):
            self.rejected(Encounter.objects.create, **{**visit, **bad})
        row = Encounter.objects.create(**visit, assisted_by=self.staff)
        self.assertEqual((row.status, row.encounter_type), ("OPEN", "OPD"))
        with self.assertRaises(ProtectedError):
            self.patient.delete()
        with self.assertRaises(ProtectedError):
            self.site.delete()

    def test_consent_chain_constraints_and_immutability(self):
        row, _ = append_decision(**self.decision, decision="GRANTED", request_id=uuid4())
        self.assertTrue(ConsentRecord.permits(self.patient, row.purpose))
        fields = dict(facility=self.site, patient=self.patient, created_by=self.user,
                      decision="GRANTED", purpose=row.purpose, revision=2, previous_record=row,
                      effective_at=timezone.now(), language_code="hi", consent_method="TAP", policy_version="demo")
        for bad in ({"revision": 3}, {"purpose": "AI_ASSISTANCE"}, {"review_pending": True},
                    {"facility": self.second}, {"given_by": "GUARDIAN"}, {"expires_at":row.effective_at},
                    {"previous_record": None}, {"revision": 0}):
            self.rejected(ConsentRecord.objects.create, **{**fields, **bad})
        self.rejected(ConsentRecord.objects.all().update, decision="DECLINED")
        self.rejected(ConsentRecord.objects.all().delete)

    def test_stale_withdrawal_holds_until_review_and_fresh_grant(self):
        append_decision(**self.decision, decision="GRANTED", request_id=uuid4())
        held, status = append_decision(**self.decision, decision="WITHDRAWN", request_id=uuid4())
        self.assertEqual((held.revision, status, held.review_pending), (2, 202, True))
        self.assertFalse(ConsentRecord.permits(self.patient, held.purpose))
        self.rejected(ConsentRecord.objects.create, patient=self.patient, facility=self.site,
                      created_by=self.user, purpose=held.purpose, decision="WITHDRAWN",
                      previous_record=held, revision=3, effective_at=timezone.now(),
                      consent_method="TAP", policy_version="demo", language_code="hi")
        args = dict(self.decision, expected_revision=2, previous_record_id=held.pk)
        with self.assertRaises(ValidationError):
            append_decision(**args, decision="GRANTED", request_id=uuid4())
        with self.assertRaises(PermissionDenied):
            append_decision(**args, decision="WITHDRAWN", review=True, request_id=uuid4())
        self.user.user_permissions.add(Permission.objects.get(codename="review_consent"))
        args["actor"] = get_user_model().objects.get(pk=self.user.pk)
        reviewed, _ = append_decision(**args, decision="WITHDRAWN", review=True, request_id=uuid4())
        self.assertFalse(ConsentRecord.permits(self.patient, held.purpose))
        args.update(expected_revision=3, previous_record_id=reviewed.pk)
        append_decision(**args, decision="GRANTED", request_id=uuid4())
        self.assertTrue(ConsentRecord.permits(self.patient, held.purpose))

    def test_audit_scope_shape_and_immutability(self):
        fields = dict(action="PATIENT_VIEWED", entity_type="Patient", actor_user=self.user,
                      actor_membership=self.staff, facility=self.site)
        for bad in ({"actor_user": self.other}, {"actor_user": None}, {"facility": self.second},
                    {"facility": None}, {"operation_id": uuid4()}, {"action": "OPERATION_RECEIPT"}):
            self.rejected(AuditLog.objects.create, **{**fields, **bad})
        AuditLog.objects.create(**fields)
        self.rejected(AuditLog.objects.create, **fields, metadata={"transcript": "synthetic"})
        self.rejected(AuditLog.objects.create, **fields, metadata={"changed_fields": ["invalid"]})
        self.rejected(AuditLog.objects.all().update, action="CHANGED")
        self.rejected(AuditLog.objects.all().delete)

    def test_receipt_replay_conflict_and_uniqueness(self):
        def write():
            return append_decision(**self.decision, decision="GRANTED", request_id=first)
        first = uuid4()
        receipt, replayed = record_once(**self.operation, request_id=first, write=write)
        self.assertFalse(replayed)
        self.assertNotEqual(receipt.operation_id, receipt.request_id)
        self.assertEqual(record_once(**self.operation, request_id=uuid4(), write=write), (receipt, True))
        self.assertEqual(ConsentRecord.objects.count(), 1)
        with self.assertRaises(ValidationError):
            record_once(**dict(self.operation, payload={"demo": False}), request_id=uuid4(), write=write)
        receipt.pk = uuid4()
        self.rejected(receipt.save, force_insert=True)
        receipt.operation_id = uuid4()
        receipt.request_fingerprint = "invalid"
        self.rejected(receipt.save, force_insert=True)

    def test_bad_receipt_rolls_back_domain_and_audit(self):
        def write():
            row, _ = append_decision(**self.decision, decision="GRANTED", request_id=request)
            return row, 500
        request = uuid4()
        with self.assertRaises(IntegrityError):
            record_once(**self.operation, request_id=request, write=write)
        self.assertFalse(ConsentRecord.objects.exists())
        self.assertFalse(AuditLog.objects.exists())


class ReceiptConcurrencyTests(TransactionTestCase):
    def test_two_writers_commit_one_result(self):
        site = Facility.objects.create(code="A", name="Synthetic", facility_type="PHC",
                                       district="Demo", state="Demo")
        user = get_user_model().objects.create_user(username="synthetic_actor")
        staff = StaffMembership.objects.create(facility=site, user=user, role="RECEPTIONIST")
        ready = Barrier(2, timeout=10)
        key, operation = token_bytes(32), uuid4()

        def attempt():
            def write():
                ready.wait()
                return Patient.objects.create(full_name="Synthetic", facility=site, created_by=user), 201

            try:
                return record_once(facility=site, actor=user, membership=staff,
                                   operation_id=operation, request_id=uuid4(), method="POST",
                                   path="/synthetic/", keys={"demo": key}, key_version="demo",
                                   payload={"demo": True}, write=write)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(attempt) for _ in range(2)]
            results = [job.result(timeout=20) for job in futures]
        self.assertEqual(sorted(replayed for _, replayed in results), [False, True])
        self.assertEqual(results[0][0], results[1][0])
        self.assertEqual(AuditLog.objects.get().entity_id, str(Patient.objects.get().pk))
