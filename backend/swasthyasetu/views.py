"""Project-level API views."""
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """GET /api/health -> simple readiness check used by demo clients."""
    database_ok = True
    try:
        connection.ensure_connection()
    except Exception:
        database_ok = False

    payload = {
        "status": "ok" if database_ok else "degraded",
        "service": "swasthyasetu",
        "database": "ok" if database_ok else "unavailable",
        # Triage rules are draft only, not doctor-validated.
        "triage_rules": "draft",
    }
    return Response(payload, status=200 if database_ok else 503)
