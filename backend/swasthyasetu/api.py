"""Transport and access rules for the versioned JSON API only."""
from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import RequestDataTooBig
from django.db import DatabaseError
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework import exceptions
from rest_framework.authentication import SessionAuthentication
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from audit.models import AuditLog
from facilities.access import active_memberships


def secure_https_cookies(get_response):
    # Runs after SessionMiddleware and CsrfViewMiddleware have set cookies.
    def middleware(request):
        response = get_response(request)
        if request.is_secure():
            for name in (settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME):
                if name in response.cookies:
                    response.cookies[name]["secure"] = True
        return response

    return middleware


class Problem(Exception):
    def __init__(self, status, code, message, fields=None):
        self.status, self.code, self.message = status, code, message
        self.fields = fields or {}


def audit(request, action, *, user=None, membership=None, outcome="SUCCESS"):
    # Never log the request body, query, cookies, or unverified header values.
    AuditLog.objects.create(
        action=action, entity_type="StaffMembership" if membership else "Session",
        actor_user=user, actor_type="USER" if user else "ANONYMOUS",
        actor_membership=membership, facility_id=membership.facility_id if membership else None,
        outcome=outcome, request_id=request.request_id,
    )


def check_csrf(request):
    # DRF normally skips CSRF for anonymous users. Login must check it too.
    try:
        SessionAuthentication().enforce_csrf(request)
    except exceptions.PermissionDenied:
        raise Problem(403, "CSRF_FAILED", "Refresh session verification.") from None


def deadline(session, now):
    return min(session["api_started"] + 12 * 3600, now + session["api_idle_seconds"])


def refresh_session(session, now):
    expires = deadline(session, now.timestamp())
    session["api_last_seen"] = now.timestamp()
    session.set_expiry(now + timedelta(seconds=expires - now.timestamp()))
    return expires


class DatabaseSession(SessionAuthentication):
    def authenticate(self, request):
        user = request._request.user
        session = request.session
        if not user.is_authenticated or not user.is_active or "api_started" not in session:
            if request.COOKIES.get(settings.SESSION_COOKIE_NAME):
                if "api_started" in session:
                    session.flush()
                raise Problem(401, "SESSION_EXPIRED", "Sign in again.")
            raise Problem(401, "AUTHENTICATION_REQUIRED", "Sign in to continue.")
        # If a patient acquired a staff role since login, shorten the deadline
        # before granting access. Do not extend a staff session after revocation.
        if session["api_idle_seconds"] > 1800 and active_memberships(user).exists():
            session["api_idle_seconds"] = 1800
        if timezone.now().timestamp() >= deadline(session, session["api_last_seen"]):
            session.flush()
            raise Problem(401, "SESSION_EXPIRED", "Sign in again.")
        check_csrf(request)
        return user, None


class GeneralLimit(SimpleRateThrottle):
    scope = "general"
    rate = "120/min"

    def get_cache_key(self, request, view):
        return f"api:{self.scope}:{request.user.pk}"


class SourceLimit(SimpleRateThrottle):
    scope = "bootstrap"
    rate = "60/min"

    def get_cache_key(self, request, view):
        return f"api:{self.scope}:{request.META.get('REMOTE_ADDR')}"


class LoginSourceLimit(SourceLimit):
    scope = "login"
    rate = "5/min"


class AccountLimit(SimpleRateThrottle):
    rate = "5/min"

    def get_cache_key(self, request, view):
        # Account identifiers must not appear in cache keys.
        name = request.data.get("username") if isinstance(request.data, dict) else None
        if isinstance(name, str):
            return salted_hmac("api.account", name.strip().casefold()).hexdigest()
        return None


ERRORS = {
    400: ("VALIDATION_ERROR", "Check the supplied fields."),
    403: ("PERMISSION_DENIED", "Access denied."),
    404: ("RESOURCE_NOT_FOUND", "Resource unavailable."),
    405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
    406: ("NOT_ACCEPTABLE", "Request JSON responses."),
    413: ("PAYLOAD_TOO_LARGE", "Request too large."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "Send JSON."),
    429: ("RATE_LIMITED", "Too many requests. Try again later."),
    500: ("INTERNAL_ERROR", "The request could not be completed."),
    503: ("SERVICE_UNAVAILABLE", "Service temporarily unavailable."),
}


class ContractView(APIView):
    authentication_classes = [DatabaseSession]
    permission_classes = [IsAuthenticated]
    throttle_classes = [GeneralLimit]
    parser_classes = [JSONParser]
    renderer_classes = [JSONRenderer]
    query_fields = ()

    def initial(self, request, *args, **kwargs):
        request.request_id = uuid4()
        super().initial(request, *args, **kwargs)
        if any(k not in self.query_fields or len(values) != 1
               for k, values in request.query_params.lists()):
            raise exceptions.ValidationError()

    def handle_exception(self, exc):
        if isinstance(exc, Problem):
            problem = exc
        else:
            status = getattr(exc, "status_code", 500)
            if isinstance(exc, DatabaseError):
                status = 503
            elif isinstance(exc, RequestDataTooBig):
                status = 413
            code, message = ERRORS.get(status, ERRORS[500])
            if status == 429 and self.throttle_classes == [SourceLimit]:
                message = "Wait before requesting another token."
            problem = Problem(status, code, message)

        if problem.status in (401, 403, 404, 429):
            user = getattr(self.request, "_user", None)
            try:
                audit(self.request, "LOGIN_FAILURE" if problem.code == "INVALID_CREDENTIALS"
                      else "ACCESS_DENIED", user=user if user and user.is_authenticated else None,
                      membership=getattr(self.request, "acting_membership", None), outcome="DENIED")
            except DatabaseError:
                problem = Problem(503, *ERRORS[503])

        response = Response({
            "error": {"code": problem.code, "message": problem.message, "fields": problem.fields,
                      "retryable": problem.status in (429, 503)},
            "request_id": str(self.request.request_id),
        }, status=problem.status)
        if problem.status == 429:
            response["Retry-After"] = str(getattr(exc, "wait", None) or 60)
        return response

    def finalize_response(self, request, response, *args, **kwargs):
        if (200 <= response.status_code < 300 and self.authentication_classes
                and "api_started" in request.session):
            refresh_session(request.session, timezone.now())
        response["X-Request-ID"] = str(request.request_id)
        response["Cache-Control"] = "no-store"
        return super().finalize_response(request, response, *args, **kwargs)
