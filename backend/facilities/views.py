from uuid import UUID

from django.db.models import Q
from rest_framework import exceptions
from rest_framework.response import Response

from swasthyasetu.api import ContractView, Problem, audit
from .access import DIRECTORY_ROLES, active_memberships, linked_patients, membership_data
from .models import Facility, FacilityType, StaffMembership, StaffRole


def identifier(value):
    try:
        result = UUID(value or "")
    except ValueError:
        raise exceptions.ValidationError() from None
    if result.version != 4:
        raise exceptions.ValidationError()
    return result


def page(request, queryset, serialize):
    try:
        number = int(request.query_params.get("page", "1"))
        size = int(request.query_params.get("page_size", "20"))
    except ValueError:
        raise exceptions.ValidationError() from None
    if not 1 <= size <= 100 or not 1 <= number <= (2**63 - 1) // size:
        raise exceptions.ValidationError()
    offset = (number - 1) * size
    rows = list(queryset[offset:offset + size + 1])
    return Response({
        "results": [serialize(row) for row in rows[:size]],
        "pagination": {"page": number, "page_size": size, "has_next": len(rows) > size,
                       "has_previous": number > 1},
    })


class Facilities(ContractView):
    query_fields = ("facility_type", "page", "page_size")

    def get(self, request):
        user = request.user
        sites = Facility.objects.filter(
            Q(pk__in=active_memberships(user).values("facility_id"))
            | Q(pk__in=linked_patients(user).values("facility_id")),
            is_active=True,
        )
        kind = request.query_params.get("facility_type")
        if kind is not None:
            if kind not in FacilityType.values:
                raise Problem(400, "INVALID_FACILITY_TYPE", "Choose a supported facility type.")
            sites = sites.filter(facility_type=kind)
        fields = ("id", "name", "code", "facility_type", "district", "state", "is_active")
        response = page(request, sites.order_by("name", "id").values(*fields), dict)
        audit(request, "FACILITIES_VIEWED", user=user)
        return response


class Memberships(ContractView):
    query_fields = ("role", "is_active", "page", "page_size")

    def get(self, request, facility_id):
        site = identifier(request.headers.get("X-Facility-ID"))
        acting_id = identifier(request.headers.get("X-Membership-ID"))
        if site != identifier(facility_id):
            raise exceptions.NotFound()
        acting = active_memberships(request.user).filter(pk=acting_id, facility_id=site).first()
        if not acting:
            raise exceptions.NotFound()
        request.acting_membership = acting
        if acting.role not in DIRECTORY_ROLES:
            raise Problem(403, "MEMBERSHIP_ACCESS_DENIED", "Staff directory access denied.")

        staff = StaffMembership.objects.filter(facility_id=site).select_related("user")
        role = request.query_params.get("role")
        if role is not None:
            if role not in StaffRole.values:
                raise exceptions.ValidationError()
            staff = staff.filter(role=role)
        active = request.query_params.get("is_active")
        if active is not None:
            if active not in ("true", "false"):
                raise exceptions.ValidationError()
            staff = staff.filter(is_active=active == "true")
        response = page(request, staff.order_by("role", "id"), membership_data)
        audit(request, "MEMBERSHIPS_VIEWED", user=request.user, membership=acting)
        return response
