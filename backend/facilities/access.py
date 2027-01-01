"""Authoritative scope queries. Never combine roles across memberships."""
from django.contrib.auth.models import Permission
from django.db.models import Q
from django.utils import timezone

from patients.models import Patient
from .models import StaffMembership, StaffRole


DIRECTORY_ROLES = (StaffRole.FACILITY_ADMIN, StaffRole.SYSTEM_ADMIN)


def active_memberships(user):
    today = timezone.localdate()
    return StaffMembership.objects.filter(
        Q(valid_until__isnull=True) | Q(valid_until__gte=today),
        user=user, user__is_active=True, facility__is_active=True,
        is_active=True, valid_from__lte=today,
    ).order_by("facility_id", "role", "id")


def linked_patients(user):
    return Patient.objects.filter(user=user, user__is_active=True, facility__is_active=True,
                                  is_active=True, archived_at__isnull=True).order_by("facility_id", "id")


def allows_intake(member, permission):
    if member.role in (StaffRole.RECEPTIONIST, StaffRole.DOCTOR):
        return True
    if member.role != StaffRole.FACILITY_ADMIN or not permission:
        return False
    # has_perm implicitly grants superusers every chart capability.
    return Permission.objects.filter(
        Q(user=member.user_id) | Q(group__user=member.user_id),
        content_type__app_label="patients", content_type__model="patient",
        codename=permission,
    ).exists()


def membership_data(member, *, capabilities=False):
    fields = {
        "id": member.pk, "facility_id": member.facility_id, "role": member.role,
        "is_active": member.is_active, "valid_from": member.valid_from, "valid_until": member.valid_until,
    }
    if capabilities:
        # Only advertise defined capabilities. ASHA intake remains supervised.
        fields["capabilities"] = [
            name for name, perm in (("patient.search", "view_patient"),
                                    ("patient.register", "add_patient"))
            if allows_intake(member, perm)
        ]
    else:
        fields["display_name"] = member.user.get_full_name() or member.user.get_username()
    return fields
