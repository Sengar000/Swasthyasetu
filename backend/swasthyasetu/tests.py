from unittest.mock import patch
from django.db import OperationalError
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.permissions import IsAuthenticated
from rest_framework.settings import api_settings


class HealthEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_get_returns_ok(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "swasthyasetu")
        self.assertEqual(data["database"], "ok")
        self.assertEqual(data["triage_rules"], "draft")

    def test_health_with_trailing_slash(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)

    def test_health_post_not_allowed(self):
        response = self.client.post("/api/health")
        self.assertEqual(response.status_code, 405)

    def test_database_outage(self):
        with patch("swasthyasetu.views.connection.cursor", side_effect=OperationalError):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["database"], "unavailable")

    def test_new_views_require_authentication_by_default(self):
        self.assertEqual(api_settings.DEFAULT_PERMISSION_CLASSES, [IsAuthenticated])

    def test_ai_and_django_packages_are_distinct(self):
        from django.apps import apps
        from ai.triage import triage

        self.assertEqual(apps.get_app_config("triage").name, "triage")
        self.assertEqual(triage("cough")["symptoms"], ["cough"])
