"""Session bootstrap, sign-in, restoration and revocation."""
from datetime import datetime, timezone as dt_timezone

from django.contrib import auth
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from facilities.access import active_memberships, linked_patients, membership_data
from .api import (
    AccountLimit, ContractView, LoginSourceLimit, Problem, SourceLimit,
    audit, check_csrf, refresh_session,
)


def identity(user):
    return {"id": user.pk, "display_name": user.get_full_name() or user.get_username()}


class Bootstrap(ContractView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [SourceLimit]

    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class Login(ContractView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginSourceLimit]

    def post(self, request):
        check_csrf(request)
        # Unverified requests must not exhaust another account's login budget.
        limit = AccountLimit()
        if not limit.allow_request(request, self):
            self.throttled(request, limit.wait())
        data = request.data
        if (not isinstance(data, dict) or set(data) != {"username", "password"}
                or not all(isinstance(value, str) and value for value in data.values())
                or not data["username"].strip() or len(data["username"]) > 150
                or "\x00" in data["username"]):
            raise exceptions.ValidationError()
        user = auth.authenticate(request._request, username=data["username"], password=data["password"])
        if user is None or not user.is_active:
            raise Problem(401, "INVALID_CREDENTIALS", "Check login details.")

        now = timezone.now()
        patient_only = linked_patients(user).exists() and not active_memberships(user).exists()
        try:
            with transaction.atomic():
                # Django otherwise retains the key on a same-account login.
                request.session.flush()
                auth.login(request._request, user)
                request.session["api_started"] = now.timestamp()
                request.session["api_idle_seconds"] = 3600 if patient_only else 1800
                expires = refresh_session(request.session, now)
                audit(request, "LOGIN_SUCCESS", user=user)
        except Exception:
            # SessionMiddleware must not save an authenticated session after a failed audit.
            request.session.clear()
            raise
        return Response({
            "authenticated": True,
            "user": identity(user),
            "csrf_token": get_token(request),
            "expires_at": datetime.fromtimestamp(expires, dt_timezone.utc).isoformat().replace("+00:00", "Z"),
        })


class Me(ContractView):
    def get(self, request):
        user = request.user
        memberships = [membership_data(m, capabilities=True) for m in active_memberships(user)]
        links = list(linked_patients(user).values("id", "facility_id"))
        audit(request, "SESSION_RESTORED", user=user)
        return Response({"user": identity(user), "memberships": memberships, "linked_patients": links})


class Logout(ContractView):
    def post(self, request):
        if request.data != {}:
            raise exceptions.ValidationError()
        user = request.user
        auth.logout(request._request)
        audit(request, "LOGOUT", user=user)
        return Response(status=204)
