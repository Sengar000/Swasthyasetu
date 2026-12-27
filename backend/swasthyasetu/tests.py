from django.test import TestCase
from rest_framework.test import APIClient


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
