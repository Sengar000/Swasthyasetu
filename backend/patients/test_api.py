import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.db import connections
from django.test import TestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient

from audit.models import AuditLog
from facilities.models import Facility, StaffMembership
from .access import ScopedView
from .models import ConsentRecord, Encounter, Patient

FIXTURES = json.loads((Path(__file__).resolve().parents[1] /
                       "docs/api/fixtures/phase-2.json").read_text(encoding="utf-8"))
PATIENTS = "/api/v1/patients/"
SEARCH = PATIENTS + "search/"
VISITS = "/api/v1/encounters/"


def uid():
    return str(uuid4())


class IntakeSetup:
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient(enforce_csrf_checks=True)
        password = uid()
        self.user = User.objects.create_user(username="demo-intake", password=password)
        self.member = self.scope("TEST-01")
        token = self.client.get("/api/v1/auth/csrf/").json()["csrf_token"]
        login = self.client.post("/api/v1/auth/login/", {
            "username": self.user.username, "password": password,
        }, format="json", HTTP_X_CSRFTOKEN=token)
        self.headers["HTTP_X_CSRFTOKEN"] = login.json()["csrf_token"]
        self.registration = FIXTURES[7]["request"]["body"].copy()
        self.detail = PATIENTS + self.registration["id"] + "/"
        self.consents = self.detail + "consents/"
        self.visit = FIXTURES[12]["request"]["body"].copy()

    def scope(self, code):
        facility = Facility.objects.create(code=code, name="Demo", facility_type="PHC",
                                           district="Demo", state="Demo")
        member = StaffMembership.objects.create(user=self.user, facility=facility, role="RECEPTIONIST")
        self.headers = dict(HTTP_X_FACILITY_ID=str(facility.pk), HTTP_X_MEMBERSHIP_ID=str(member.pk),
                            **{k: v for k, v in getattr(self, "headers", {}).items() if k == "HTTP_X_CSRFTOKEN"})
        return member

    def send(self, path, status, body=None, key=None, tag=None):
        headers = self.headers.copy()
        if body is None:
            response = self.client.get(path, **headers)
        else:
            if key != "":
                headers["HTTP_IDEMPOTENCY_KEY"] = key or uid()
            method = self.client.post
            if path == self.detail:
                method = self.client.patch
                if tag:
                    headers["HTTP_IF_MATCH"] = tag
            response = method(path, body, format="json", **headers)
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def register(self, key=None):
        return self.send(PATIENTS, 201, self.registration, key)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class IntakeTests(IntakeSetup, TestCase):
    def test_intake_fixture_response_shapes(self):
        def check(number, body):
            expected = FIXTURES[number - 1]["response"]["body"]
            self.assertEqual(set(body), set(expected), number)
            if "results" in expected:
                self.assertEqual(set(body["results"][0]), set(expected["results"][0]))

        check(8, self.register())
        check(7, self.send(SEARCH, 200, FIXTURES[6]["request"]["body"], ""))
        check(9, self.send(self.detail, 200))
        check(10, self.send(self.detail, 200, FIXTURES[9]["request"]["body"], tag='"1"'))
        decision = FIXTURES[11]["request"]["body"]
        grant = dict(decision, id=decision["previous_record_id"], decision="GRANTED",
                     previous_record_id=None, expected_revision=0)
        self.send(self.consents, 201, grant)
        check(11, self.send(self.consents + "?purpose=VOICE_PROCESSING&history=false", 200))
        check(12, self.send(self.consents, 201, decision))
        check(13, self.send(VISITS, 201, self.visit))
        check(14, self.send(VISITS + self.visit["id"] + "/", 200))

    def test_registration_replay_cannot_read_updated_profile_without_view_permission(self):
        admin = StaffMembership.objects.create(user=self.user, facility=self.member.facility,
                                               role="FACILITY_ADMIN")
        self.user.user_permissions.add(Permission.objects.get(
            content_type__app_label="patients", codename="add_patient"))
        self.headers["HTTP_X_MEMBERSHIP_ID"] = str(admin.pk)
        key = uid()
        created = self.register(key)
        self.assertEqual(self.register(key), created)
        Patient.objects.update(phone="0000000000")
        self.send(self.detail, 403)
        self.send(PATIENTS, 403, self.registration, key)
        self.assertEqual(Patient.objects.count(), 1)

    def test_admin_needs_explicit_permission_even_for_superusers(self):
        self.register()
        admin = StaffMembership.objects.create(user=self.user, facility=self.member.facility,
                                               role="FACILITY_ADMIN")
        self.headers["HTTP_X_MEMBERSHIP_ID"] = str(admin.pk)
        self.user.is_superuser = True
        self.user.save()
        self.send(self.detail, 403)
        self.user.user_permissions.add(Permission.objects.get(
            content_type__app_label="patients", codename="view_patient"))
        memberships = self.client.get("/api/v1/auth/me/").json()["memberships"]
        restored = next(m for m in memberships if m["id"] == str(admin.pk))
        self.assertEqual(restored["capabilities"], ["patient.search"])
        self.send(self.detail, 200)
        self.send(self.detail, 403, {"phone": None}, tag='"1"')
        self.send(self.consents, 403)

    def test_head_cannot_satisfy_identity_review(self):
        self.register()
        self.client.head(self.detail, **self.headers)
        self.send(self.detail, 403, {"phone": None}, tag='"1"')

    def test_record_id_conflict_code(self):
        self.register()
        body = dict(self.registration, full_name="Synthetic B")
        error = self.send(PATIENTS, 409, body)["error"]
        self.assertEqual(error["code"], "RECORD_ID_CONFLICT")

    def test_duplicate_review_cannot_survive_care_withdrawal(self):
        key = uid()
        patient = self.register(key)
        self.send(SEARCH, 200, FIXTURES[6]["request"]["body"])
        withdrawal = dict(FIXTURES[11]["request"]["body"], purpose="CARE_REGISTRATION",
                          previous_record_id=patient["registration_consent_id"])
        self.send(self.consents, 201, withdrawal)
        self.send(PATIENTS, 403, self.registration, key)
        review = dict(decision="DISTINCT_PERSON", reason_code="SHARED_FAMILY_DETAILS")
        self.send(PATIENTS, 403, dict(self.registration, id=uid(), duplicate_review=review))
        self.assertEqual(Patient.objects.count(), 1)

    def test_unverified_representation_and_asha(self):
        grant = dict(self.registration["registration_consent"], given_by="GUARDIAN",
                     representative_name="Synthetic Guardian", consent_method="GUARDIAN_CONFIRMATION")
        self.send(PATIENTS, 400, dict(self.registration, registration_consent=grant))
        self.register()
        self.send(VISITS, 403, dict(self.visit, registration_mode="ASHA_ASSISTED"))
        asha = StaffMembership.objects.create(user=self.user, facility=self.member.facility, role="ASHA")
        self.headers["HTTP_X_MEMBERSHIP_ID"] = str(asha.pk)
        self.send(self.detail, 403)
        self.send(SEARCH, 403, FIXTURES[6]["request"]["body"])

    def test_retry_and_profile_version(self):
        key = uid()
        created = self.register(key)
        self.assertEqual(self.register(key), created)
        self.assertEqual(ConsentRecord.objects.count(), 1)
        self.send(PATIENTS, 409, dict(self.registration, village="Changed"), key)
        self.assertEqual(self.send(self.detail, 200)["version"], 1)
        update = {"preferred_language": "mr-IN"}
        self.send(self.detail, 428, update)
        key = uid()
        for _ in range(2):
            self.assertEqual(self.send(self.detail, 200, update, key, '"1"')["version"], 2)
        self.send(self.detail, 412, update, tag='"1"')
        self.assertEqual(AuditLog.objects.filter(action="PATIENT_UPDATED").count(), 1)

    def test_duplicate_review(self):
        self.register()
        second = dict(self.registration, id=uid())
        self.send(PATIENTS, 409, second)
        second["duplicate_review"] = dict(decision="DISTINCT_PERSON", reason_code="SHARED_FAMILY_DETAILS")
        self.send(PATIENTS, 403, second)
        self.send(SEARCH, 400, {"full_name": "Demo"})
        result = self.send(SEARCH, 200, FIXTURES[6]["request"]["body"], "")
        self.assertEqual(result["results"], FIXTURES[6]["response"]["body"]["results"])
        self.send(PATIENTS, 201, second)
        self.assertTrue(AuditLog.objects.filter(action="DUPLICATE_REVIEWED").exists())

    def test_validation_and_rollback(self):
        self.send(PATIENTS, 400, self.registration, "")
        for changes in ({"user_id": 2}, {"phone": "123"}, {"date_of_birth": "2999-01-01"},
                        {"registration_consent": {}}, {"sex": 3}, {"estimated_age": {
                            "value": 2, "unit": "YEARS", "recorded_on": "2020-01-01"}}):
            self.send(PATIENTS, 400, dict(self.registration, **changes))
        with patch("patients.api_views.append_decision", side_effect=RuntimeError):
            self.send(PATIENTS, 500, self.registration)
        self.assertFalse(Patient.objects.exists())
        self.assertFalse(AuditLog.objects.filter(action="OPERATION_RECEIPT").exists())

    def test_facility_boundary(self):
        self.register()
        visit = self.send(VISITS, 201, self.visit)
        self.scope("TEST-02")
        for path in (self.detail, self.consents, VISITS + visit["id"] + "/"):
            self.send(path, 404)
        self.send(self.detail, 404, {"phone": None}, tag='"1"')
        self.send(VISITS, 404, dict(self.visit, id=uid()))
        self.send(self.consents, 404, FIXTURES[11]["request"]["body"])
        self.assertFalse(self.send(SEARCH, 200, FIXTURES[6]["request"]["body"])["results"])

    def test_hold_blocks_care_and_preserves_history(self):
        created = self.register()
        decision = dict(FIXTURES[11]["request"]["body"], purpose="CARE_REGISTRATION",
                        previous_record_id=None, expected_revision=0)
        key = uid()
        held = self.send(self.consents, 202, decision, key)
        self.assertTrue(held["review_pending"])
        self.assertEqual(held["previous_record_id"], created["registration_consent_id"])
        self.assertEqual(self.send(self.consents, 202, decision, key), held)
        self.send(self.consents, 409, dict(decision, id=uid(), decision="GRANTED",
                                          expected_revision=2, previous_record_id=held["id"]))
        self.send(self.detail, 403)
        self.send(VISITS, 403, self.visit)
        self.assertFalse(self.send(SEARCH, 200, FIXTURES[6]["request"]["body"])["results"])
        history = self.send(self.consents + "?history=true", 200)["results"]
        self.assertEqual([r["revision"] for r in history], [2, 1])
        self.assertFalse(any(r["effective"] for r in history))

    def test_independent_consent(self):
        self.register()
        decision = FIXTURES[11]["request"]["body"]
        grant = dict(decision, id=decision["previous_record_id"], decision="GRANTED",
                     previous_record_id=None, expected_revision=0)
        self.assertTrue(self.send(self.consents, 201, grant)["effective"])
        self.send(self.consents, 409, dict(grant, id=uid()))
        self.assertFalse(self.send(self.consents, 201, decision)["effective"])
        rows = self.send(self.consents + "?purpose=VOICE_PROCESSING", 200)["results"]
        self.assertEqual([r["revision"] for r in rows], [2])
        self.send(VISITS, 201, self.visit)

    def test_visit_replay_and_duplicate(self):
        self.register()
        key = uid()
        visit = self.send(VISITS, 201, self.visit, key)
        self.assertEqual(self.send(VISITS, 201, self.visit, key), visit)
        self.assertEqual(Encounter.objects.get().assisted_by, self.member)
        self.send(VISITS, 409, dict(self.visit, id=uid()))
        detail = self.send(VISITS + visit["id"] + "/", 200)
        self.assertEqual(detail["age_snapshot"]["source"], "DATE_OF_BIRTH")
        self.assertEqual(detail["available_actions"], ["VIEW_CONSENTS"])

    def test_patient_scope(self):
        self.register()
        Patient.objects.update(user=self.user)
        self.headers.pop("HTTP_X_MEMBERSHIP_ID")
        self.send(SEARCH, 403, FIXTURES[6]["request"]["body"])
        version = self.send(self.detail, 200)["version"]
        self.send(self.detail, 403, {"full_name": "Change"}, tag=f'"{version}"')
        self.send(self.detail, 200, {"phone": None}, tag=f'"{version}"')
        self.send(VISITS, 403, self.visit)
        self.send(VISITS, 201, dict(self.visit, registration_mode="SELF"))

    def test_review_csrf_and_revocation(self):
        self.register()
        self.send(self.detail, 403, {"phone": None}, tag='"1"')
        self.headers.pop("HTTP_X_CSRFTOKEN")
        self.send(SEARCH, 403, FIXTURES[6]["request"]["body"])
        self.member.is_active = False
        self.member.save()
        self.send(self.detail, 404)

    def test_estimate_snapshot_and_masking(self):
        self.registration.update(date_of_birth=None, phone="0000000000", estimated_age={
            "value": 8, "unit": "MONTHS", "recorded_on": "2025-01-01"})
        self.register()
        result = self.send(SEARCH, 200, {"phone": "0000000000"})["results"][0]
        self.assertEqual(result["phone_masked"], "******0000")
        visit = self.send(VISITS, 201, self.visit)
        self.assertEqual(visit["age_snapshot"]["value"], 8)
        self.send(self.detail, 200)
        self.send(self.detail, 200, {"estimated_age": None}, tag='"1"')
        restored = self.send(VISITS + visit["id"] + "/", 200)
        self.assertEqual(restored["age_snapshot"], visit["age_snapshot"])


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ConcurrentIntakeTests(IntakeSetup, TransactionTestCase):
    def test_revocation_between_scope_selection_and_patient_lock(self):
        self.register()
        original = ScopedView.patient

        def revoke(view, *args, **kwargs):
            with ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(self.revoke_membership).result(timeout=10)
            return original(view, *args, **kwargs)

        with patch.object(ScopedView, "patient", revoke):
            self.send(VISITS, 404, self.visit)
        self.assertFalse(Encounter.objects.exists())

    def revoke_membership(self):
        try:
            StaffMembership.objects.filter(pk=self.member.pk).update(is_active=False)
        finally:
            connections.close_all()

    def test_encounter_projection_after_patient_lock(self):
        self.register()
        visit = self.send(VISITS, 201, self.visit)
        original = ScopedView.patient

        def close_visit(view, *args, **kwargs):
            Encounter.objects.filter(pk=visit["id"]).update(status="CANCELLED")
            return original(view, *args, **kwargs)

        with patch.object(ScopedView, "patient", close_visit):
            result = self.send(VISITS + visit["id"] + "/", 200)
        self.assertEqual((result["status"], result["version"]), ("CANCELLED", 2))

    def race(self, method, path, bodies, keys, **headers):
        ready = Barrier(2, timeout=10)

        def submit(index):
            client = APIClient(enforce_csrf_checks=True)
            client.cookies.update(self.client.cookies)
            try:
                ready.wait()
                return getattr(client, method)(path, bodies[index], format="json",
                                               HTTP_IDEMPOTENCY_KEY=keys[index],
                                               **self.headers, **headers).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return sorted(pool.map(submit, range(2)))

    def test_same_registration_key_and_competing_updates(self):
        self.assertEqual(self.race("post", PATIENTS, [self.registration] * 2, [uid()] * 2), [201, 201])
        self.assertEqual(ConsentRecord.objects.count(), 1)
        self.send(self.detail, 200)
        edits = [{"preferred_language": value} for value in ("mr-IN", "gu-IN")]
        self.assertEqual(self.race("patch", self.detail, edits, [uid(), uid()], HTTP_IF_MATCH='"1"'),
                         [200, 412])
        self.assertEqual(Patient.objects.get().version, 2)

    def test_competing_registrations(self):
        bodies = [self.registration, dict(self.registration, id=uid())]
        self.assertEqual(self.race("post", PATIENTS, bodies, [uid(), uid()]), [201, 409])
        self.assertEqual(Patient.objects.count(), 1)

    def test_concurrent_grant_cannot_override_withdrawal(self):
        patient = self.register()
        withdrawal = dict(FIXTURES[11]["request"]["body"], purpose="CARE_REGISTRATION",
                          previous_record_id=patient["registration_consent_id"])
        grant = dict(withdrawal, id=uid(), decision="GRANTED")
        statuses = self.race("post", self.consents, [withdrawal, grant], [uid(), uid()])
        self.assertIn(statuses, ([201, 202], [201, 409]))
        latest = self.send(self.consents, 200)["results"][0]
        self.assertEqual(latest["decision"], "WITHDRAWN")
        self.assertEqual(latest["review_pending"], 202 in statuses)
        self.send(VISITS, 403, self.visit)
