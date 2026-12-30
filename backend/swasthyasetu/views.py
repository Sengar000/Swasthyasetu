"""Project-level API views."""
from django.db import DatabaseError, connection
from ai.triage import RULE_STATUS
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """GET /api/health -> simple readiness check used by demo clients."""
    database_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            database_ok = cursor.fetchone() == (1,)
    except DatabaseError:
        database_ok = False

    payload = {
        "status": "ok" if database_ok else "degraded",
        "service": "swasthyasetu",
        "database": "ok" if database_ok else "unavailable",
        # Triage rules are draft only, not doctor-validated.
        "triage_rules": RULE_STATUS,
    }
    return Response(payload, status=200 if database_ok else 503)
