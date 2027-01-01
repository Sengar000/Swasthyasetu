import json
from datetime import timedelta
from secrets import token_urlsafe
from unittest.mock import patch
from uuid import UUID, uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from audit.models import AuditLog
from facilities.models import Facility, StaffMembership
from patients.models import Patient

CSRF = "/api/v1/auth/csrf/"
LOGIN = "/api/v1/auth/login/"
ME = "/api/v1/auth/me/"
LOGOUT = "/api/v1/auth/logout/"
SITES = "/api/v1/facilities/"


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SessionContractTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient(enforce_csrf_checks=True)
        self.password = token_urlsafe()
        self.user = get_user_model().objects.create_user(
            username="demo_reception", password=self.password, first_name="Demo", last_name="Reception"
        )
        self.credentials = {"username": self.user.username, "password": self.password}
        fields = dict(name="Synthetic PHC", facility_type="PHC", district="Demo", state="Demo")
        self.site = Facility.objects.create(code="A", **fields)
        self.other = Facility.objects.create(code="B", **fields)
        self.staff = StaffMembership.objects.create(user=self.user, facility=self.site, role="RECEPTIONIST")
        self.directory = f"{SITES}{self.site.pk}/memberships/"
        self.headers = {"HTTP_X_FACILITY_ID": str(self.site.pk),
                        "HTTP_X_MEMBERSHIP_ID": str(self.staff.pk)}

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        body = response.json()
        self.assertEqual(body["error"]["code"], code)
        self.assertEqual(set(body["error"]), {"code", "message", "fields", "retryable"})
        self.assertEqual(body["request_id"], response["X-Request-ID"])
        self.assertEqual(UUID(body["request_id"]).version, 4)
        self.assertEqual(response["Cache-Control"], "no-store")

    def bootstrap(self):
        response = self.client.get(CSRF)
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", response.cookies)
        self.assertEqual(response["Cache-Control"], "no-store")
        return response.json()["csrf_token"]

    def post(self, path, data, token):
        return self.client.post(path, data, format="json", HTTP_X_CSRFTOKEN=token)

    def login(self):
        response = self.post(LOGIN, self.credentials, self.bootstrap())
        self.assertEqual(response.status_code, 200, response.content)
        return response

    def admin_membership(self):
        admin = StaffMembership.objects.create(user=self.user, facility=self.site, role="FACILITY_ADMIN")
        self.headers["HTTP_X_MEMBERSHIP_ID"] = str(admin.pk)
        return admin

    def test_fixture_shapes_and_session_restore(self):
        examples = json.loads((settings.BASE_DIR / "docs/api/fixtures/phase-2.json").read_text())
        admin = self.admin_membership()
        responses = [self.client.get(CSRF), self.login(), self.client.get(ME), None,
                     self.client.get(SITES, {"facility_type": "PHC"}),
                     self.client.get(self.directory, {"role": "RECEPTIONIST"}, **self.headers)]
        responses[3] = self.post(LOGOUT, {}, responses[1].json()["csrf_token"])
        for fixture, response in zip(examples[:6], responses, strict=True):
            expected = fixture["response"]
            self.assertEqual(response.status_code, expected["status"])
            if expected["body"] is None:
                self.assertEqual(response.content, b"")
                continue
            actual = response.json()
            self.assertEqual(set(actual), set(expected["body"]))
            for key in ("results", "memberships"):
                if key in actual:
                    self.assertEqual(set(actual[key][0]), set(expected["body"][key][0]))
        roles = {m["role"]: m["capabilities"] for m in responses[2].json()["memberships"]}
        self.assertEqual(roles["RECEPTIONIST"], ["patient.search", "patient.register"])
        self.assertEqual(roles["FACILITY_ADMIN"], [])
        self.assertEqual(responses[5].json()["results"][0]["display_name"], "Demo Reception")
        self.assertTrue(AuditLog.objects.filter(actor_membership=admin, action="MEMBERSHIPS_VIEWED").exists())

    def test_anonymous_and_basic_auth_rejected(self):
        for path in (ME, SITES, self.directory):
            self.assert_error(self.client.get(path, HTTP_AUTHORIZATION="Basic invalid"),
                              401, "AUTHENTICATION_REQUIRED")
        self.assert_error(self.client.post(LOGOUT, {}, format="json"), 401, "AUTHENTICATION_REQUIRED")

    def test_login_enforces_token_and_origin(self):
        self.assert_error(self.client.post(LOGIN, self.credentials, format="json"), 403, "CSRF_FAILED")
        token = self.bootstrap()
        self.assert_error(self.post(LOGIN, self.credentials, "invalid"), 403, "CSRF_FAILED")
        result = self.client.post(LOGIN, self.credentials, format="json", HTTP_X_CSRFTOKEN=token,
                                  HTTP_ORIGIN="https://untrusted.invalid")
        self.assert_error(result, 403, "CSRF_FAILED")
        self.assertFalse(Session.objects.exists())

    def test_session_and_csrf_rotate_even_for_same_user(self):
        old_token = self.bootstrap()
        first = self.post(LOGIN, self.credentials, old_token)
        old_key = first.cookies["sessionid"].value
        self.assertTrue(first.cookies["sessionid"]["httponly"])
        self.assertEqual(first.cookies["sessionid"]["samesite"], "Lax")
        self.assert_error(self.post(LOGOUT, {}, old_token), 403, "CSRF_FAILED")
        second = self.post(LOGIN, self.credentials, first.json()["csrf_token"])
        self.assertNotEqual(old_key, second.cookies["sessionid"].value)
        self.assertFalse(Session.objects.filter(pk=old_key).exists())
        self.assert_error(self.post(LOGOUT, {}, first.json()["csrf_token"]), 403, "CSRF_FAILED")
        self.assertEqual(self.post(LOGOUT, {}, second.json()["csrf_token"]).status_code, 204)
        self.assertFalse(Session.objects.exists())
        self.assert_error(self.client.get(ME), 401, "AUTHENTICATION_REQUIRED")

    def test_https_secure_cookies(self):
        token = self.client.get(CSRF, secure=True).json()["csrf_token"]
        response = self.client.post(LOGIN, self.credentials, format="json", secure=True,
                                    HTTP_ORIGIN="https://testserver", HTTP_X_CSRFTOKEN=token)
        for cookie in ("csrftoken", "sessionid"):
            self.assertTrue(response.cookies[cookie]["secure"])

    def test_invalid_login_and_sensitive_audit(self):
        token = self.bootstrap()
        self.assert_error(self.post(LOGIN, dict(self.credentials, password="wrong"), token),
                          401, "INVALID_CREDENTIALS")
        self.user.is_active = False
        self.user.save()
        self.assert_error(self.post(LOGIN, self.credentials, token), 401, "INVALID_CREDENTIALS")
        self.assertEqual(AuditLog.objects.filter(action="LOGIN_FAILURE").count(), 2)
        events = str(list(AuditLog.objects.values()))
        for secret in (self.user.username, self.password, token, "wrong"):
            self.assertNotIn(secret, events)

    def test_invalid_postgres_username(self):
        data = dict(self.credentials, username="demo\x00user")
        self.assert_error(self.post(LOGIN, data, self.bootstrap()), 400, "VALIDATION_ERROR")

    def test_strict_json_and_method(self):
        token = self.bootstrap()
        for data in (dict(self.credentials, role="DOCTOR"), {"username": "x"}, ["wrong"]):
            self.assert_error(self.post(LOGIN, data, token), 400, "VALIDATION_ERROR")
        self.assert_error(self.client.get(LOGIN), 405, "METHOD_NOT_ALLOWED")
        self.assert_error(self.client.post(LOGIN, "{", content_type="application/json",
                                           HTTP_X_CSRFTOKEN=token), 400, "VALIDATION_ERROR")

    def test_account_and_source_limits(self):
        token = self.bootstrap()
        for i in range(5):
            response = self.client.post(LOGIN, dict(self.credentials, password="wrong"), format="json",
                                        HTTP_X_CSRFTOKEN=token, REMOTE_ADDR=f"192.0.2.{i}")
            self.assertEqual(response.status_code, 401)
        limited = self.post(LOGIN, self.credentials, token)
        self.assert_error(limited, 429, "RATE_LIMITED")
        self.assertGreater(int(limited["Retry-After"]), 0)
        cache.clear()
        for i in range(5):
            self.post(LOGIN, {"username": f"test-{i}", "password": "wrong"}, token)
        self.assert_error(self.post(LOGIN, self.credentials, token), 429, "RATE_LIMITED")

    def test_bootstrap_limit(self):
        for _ in range(60):
            self.bootstrap()
        self.assert_error(self.client.get(CSRF), 429, "RATE_LIMITED")

    def test_database_session_expiry_and_disabled_user(self):
        self.login()
        Session.objects.update(expire_date=timezone.now()-timedelta(seconds=1))
        self.assert_error(self.client.get(ME), 401, "SESSION_EXPIRED")
        self.login()
        self.user.is_active = False
        self.user.save()
        self.assert_error(self.client.get(ME), 401, "SESSION_EXPIRED")
        self.assertFalse(Session.objects.filter(expire_date__gt=timezone.now()).exists())

    def test_staff_idle_refresh_and_absolute_limit(self):
        start = timezone.now()
        with patch("django.utils.timezone.now", return_value=start):
            response = self.login()
        self.assertEqual(response.json()["expires_at"], (start+timedelta(minutes=30)).isoformat().replace("+00:00", "Z"))
        for minute in range(25, 720, 25):
            with patch("django.utils.timezone.now", return_value=start+timedelta(minutes=minute)):
                self.assertEqual(self.client.get(ME).status_code, 200)
        self.assertEqual(Session.objects.get().expire_date, start+timedelta(hours=12))
        with patch("django.utils.timezone.now", return_value=start+timedelta(hours=12)):
            self.assert_error(self.client.get(ME), 401, "SESSION_EXPIRED")

    def test_session_expires_after_inactivity(self):
        self.login()
        with patch("django.utils.timezone.now", return_value=timezone.now()+timedelta(minutes=31)):
            self.assert_error(self.client.get(ME), 401, "SESSION_EXPIRED")

    def test_new_staff_role_does_not_inherit_long_patient_session(self):
        self.staff.is_active = False
        self.staff.save()
        Patient.objects.create(user=self.user, facility=self.site,
                               full_name="Synthetic A", created_by=self.user)
        self.login()
        self.admin_membership()
        with patch("django.utils.timezone.now", return_value=timezone.now()+timedelta(minutes=31)):
            self.assert_error(self.client.get(self.directory, **self.headers), 401, "SESSION_EXPIRED")

    def test_general_limit_and_denial_audit(self):
        self.login()
        with patch("swasthyasetu.api.GeneralLimit.rate", "1/min"):
            self.assertEqual(self.client.get(ME).status_code, 200)
            response = self.client.get(SITES)
        self.assert_error(response, 429, "RATE_LIMITED")
        self.assertTrue(AuditLog.objects.filter(action="ACCESS_DENIED", actor_user=self.user,
                                               request_id=response["X-Request-ID"]).exists())

    def test_linked_patient_only_gets_own_active_scope(self):
        self.staff.is_active = False
        self.staff.save()
        patient = Patient.objects.create(user=self.user, facility=self.other,
                                         full_name="Synthetic A", created_by=self.user)
        Patient.objects.create(facility=self.site, full_name="Synthetic B", created_by=self.user)
        start = timezone.now()
        with patch("django.utils.timezone.now", return_value=start):
            self.login()
        self.assertEqual(Session.objects.get().expire_date, start+timedelta(hours=1))
        me = self.client.get(ME).json()
        self.assertEqual(me["memberships"], [])
        self.assertEqual(me["linked_patients"], [{"id": str(patient.pk), "facility_id": str(self.other.pk)}])
        self.assertEqual([r["code"] for r in self.client.get(SITES).json()["results"]], ["B"])
        self.assert_error(self.client.get(self.directory, **self.headers), 404, "RESOURCE_NOT_FOUND")
        patient.archived_at = timezone.now()
        patient.save()
        self.assertEqual(self.client.get(ME).json()["linked_patients"], [])

    def test_cross_site_and_role_union_denied(self):
        self.login()
        self.admin_membership()
        forged = dict(self.headers, HTTP_X_MEMBERSHIP_ID=str(self.staff.pk))
        self.assert_error(self.client.get(self.directory, **forged), 403, "MEMBERSHIP_ACCESS_DENIED")
        self.assert_error(self.client.get(self.directory), 400, "VALIDATION_ERROR")
        other_path = f"{SITES}{self.other.pk}/memberships/"
        self.assert_error(self.client.get(other_path, **self.headers), 404, "RESOURCE_NOT_FOUND")
        self.headers["HTTP_X_FACILITY_ID"] = str(self.other.pk)
        self.assert_error(self.client.get(other_path, **self.headers), 404, "RESOURCE_NOT_FOUND")
        self.assertEqual(len(self.client.get(SITES).json()["results"]), 1)

    def test_forged_membership_and_unscoped_superuser(self):
        self.user.is_staff = self.user.is_superuser = True
        self.user.save()
        self.login()
        other = get_user_model().objects.create_user(username="synthetic_admin")
        stolen = StaffMembership.objects.create(user=other, facility=self.site, role="SYSTEM_ADMIN")
        self.headers["HTTP_X_MEMBERSHIP_ID"] = str(stolen.pk)
        self.assert_error(self.client.get(self.directory, **self.headers), 404, "RESOURCE_NOT_FOUND")
        scoped = StaffMembership.objects.create(user=self.user, facility=self.site, role="SYSTEM_ADMIN")
        self.headers["HTTP_X_MEMBERSHIP_ID"] = str(scoped.pk)
        self.assertEqual(self.client.get(self.directory, **self.headers).status_code, 200)

    def test_revoked_expired_future_or_inactive_site(self):
        self.login()
        admin = self.admin_membership()
        today = timezone.localdate()
        for change in ({"is_active": False}, {"is_active": True, "valid_from": today+timedelta(days=1)},
                       {"valid_from": today-timedelta(days=2), "valid_until": today-timedelta(days=1)}):
            StaffMembership.objects.filter(pk=admin.pk).update(**change)
            self.assert_error(self.client.get(self.directory, **self.headers), 404, "RESOURCE_NOT_FOUND")
            self.assertEqual(len(self.client.get(ME).json()["memberships"]), 1)
        self.site.is_active = False
        self.site.save()
        self.assertEqual(self.client.get(SITES).json()["results"], [])
        self.assertEqual(self.client.get(ME).json()["memberships"], [])

    def test_filters_and_pagination(self):
        self.admin_membership()
        self.login()
        StaffMembership.objects.create(user=self.user, facility=self.other, role="DOCTOR")
        first = self.client.get(SITES, {"page_size": 1}).json()
        self.assertTrue(first["pagination"]["has_next"])
        self.assertEqual(self.client.get(SITES, {"facility_type": "CHC"}).json()["results"], [])
        self.assert_error(self.client.get(SITES, {"facility_type": "bad"}), 400, "INVALID_FACILITY_TYPE")
        for query in ({"page_size": 101}, {"page": 0}, {"extra": "x"}):
            self.assert_error(self.client.get(SITES, query), 400, "VALIDATION_ERROR")
        directory = self.client.get(self.directory, **self.headers).json()["results"]
        self.assertEqual(len(directory), 2)
        for item in directory:
            self.assertEqual(item["facility_id"], str(self.site.pk))
            self.assertNotIn("user_id", item)
        self.assert_error(self.client.get(self.directory, {"is_active": "unknown"}, **self.headers),
                          400, "VALIDATION_ERROR")
        self.assert_error(self.client.get(SITES+"not-a-uuid/memberships/", **self.headers),
                          400, "VALIDATION_ERROR")
