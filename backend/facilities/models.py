from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from swasthyasetu.base_models import MutableRecord, required_text


class FacilityType(models.TextChoices):
    SUB_CENTRE = "SUB_CENTRE"
    PHC = "PHC"
    CHC = "CHC"
    DISTRICT_HOSPITAL = "DISTRICT_HOSPITAL"
    HOSPITAL = "HOSPITAL"


class StaffRole(models.TextChoices):
    ASHA = "ASHA"
    RECEPTIONIST = "RECEPTIONIST"
    DOCTOR = "DOCTOR"
    PHARMACIST = "PHARMACIST"
    FACILITY_ADMIN = "FACILITY_ADMIN"
    CMO = "CMO"
    SYSTEM_ADMIN = "SYSTEM_ADMIN"


class Facility(MutableRecord):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=160)
    facility_type = models.CharField(max_length=20, choices=FacilityType)
    address = models.TextField(null=True, blank=True)
    village = models.CharField(max_length=100, null=True, blank=True)
    block = models.CharField(max_length=100, null=True, blank=True)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6, null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    contact_phone = models.CharField(max_length=16, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta(MutableRecord.Meta):
        indexes = [models.Index(fields=["state", "district", "block"])]
        constraints = MutableRecord.Meta.constraints + [
            required_text("code", "facility_code_required"),
            required_text("name", "facility_name_required"),
            required_text("state", "facility_state_required"),
            required_text("district", "facility_district_required"),
            models.CheckConstraint(condition=Q(facility_type__in=FacilityType.values), name="facility_type_valid"),
            models.CheckConstraint(condition=Q(pincode__regex=r"^[0-9]{6}$"), name="facility_pin_valid"),
            models.CheckConstraint(
                condition=Q(latitude__isnull=True, longitude__isnull=True)
                | Q(latitude__isnull=False, longitude__isnull=False,
                    latitude__range=(-90, 90), longitude__range=(-180, 180)),
                name="facility_coordinates_valid",
            ),
        ]


class StaffMembership(MutableRecord):
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT, db_index=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, db_index=False)
    role = models.CharField(max_length=30, choices=StaffRole)
    employee_code = models.CharField(max_length=40, null=True, blank=True)
    specialization = models.CharField(max_length=100, null=True, blank=True)
    registration_number = models.CharField(max_length=80, null=True, blank=True)
    valid_from = models.DateField(default=timezone.localdate)
    valid_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta(MutableRecord.Meta):
        indexes = [models.Index(fields=["user", "facility", "is_active"])]
        constraints = MutableRecord.Meta.constraints + [
            models.UniqueConstraint(fields=["facility", "user", "role"], name="staff_unique_role"),
            models.UniqueConstraint(fields=["id", "facility"], name="staff_facility_key"),
            models.CheckConstraint(condition=Q(role__in=StaffRole.values), name="staff_role_valid"),
            models.CheckConstraint(condition=Q(valid_until__gte=F("valid_from")), name="staff_dates_valid"),
        ]

    def is_current(self):
        today = timezone.localdate()
        return (self.is_active and self.user.is_active and self.facility.is_active
                and self.valid_from <= today and (self.valid_until is None or today <= self.valid_until))
