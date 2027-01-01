from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Now, TruncDate
from django.utils import timezone

from facilities.models import Facility, StaffMembership
from swasthyasetu.base_models import MutableRecord, Record, required_text

AGE_UNITS = ("DAYS", "WEEKS", "MONTHS", "YEARS")
PURPOSES = ("CARE_REGISTRATION", "VOICE_PROCESSING", "AI_ASSISTANCE",
            "REFERRAL_SHARING", "FOLLOW_UP_CONTACT")
DECISIONS = ("GRANTED", "DECLINED", "WITHDRAWN")
METHODS = ("TAP", "VERBAL_ATTESTATION", "ASSISTED_CONFIRMATION", "GUARDIAN_CONFIRMATION")
RESPONDENTS = ("PATIENT", "GUARDIAN")
VISITS = ("OPD", "EMERGENCY", "FOLLOW_UP", "REMOTE", "REFERRAL")
MODES = ("SELF", "ASHA_ASSISTED", "STAFF_ASSISTED", "OFFLINE")
STATES = ("PROVISIONAL", "OPEN", "AWAITING_REVIEW", "QUEUED",
          "IN_CONSULTATION", "COMPLETED", "REFERRED", "CANCELLED")


def choices(values):
    return [(value, value) for value in values]


class Patient(MutableRecord):
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT, db_index=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="registered_patients")
    patient_number = models.CharField(max_length=30, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    full_name = models.CharField(max_length=150)
    date_of_birth = models.DateField(null=True, blank=True)
    estimated_age_value = models.SmallIntegerField(null=True, blank=True)
    estimated_age_unit = models.CharField(max_length=10, choices=choices(AGE_UNITS), null=True, blank=True)
    age_recorded_on = models.DateField(null=True, blank=True)
    sex = models.CharField(max_length=20, default="UNKNOWN")
    phone = models.CharField(max_length=16, null=True, blank=True)
    village = models.CharField(max_length=120, null=True, blank=True)
    preferred_language = models.CharField(max_length=35, null=True, blank=True)
    guardian_name = models.CharField(max_length=150, null=True, blank=True)
    guardian_phone = models.CharField(max_length=16, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta(MutableRecord.Meta):
        indexes = [
            models.Index(fields=["facility", "phone"]),
            models.Index(fields=["facility", "full_name"]),
        ]
        constraints = MutableRecord.Meta.constraints + [
            models.UniqueConstraint(fields=["id", "facility"], name="patient_facility_key"),
            models.UniqueConstraint(fields=["facility", "patient_number"], name="patient_number_local"),
            models.UniqueConstraint(fields=["facility", "user"], name="patient_user_local"),
            required_text("full_name", "patient_name_required"),
            required_text("patient_number", "patient_number_nonblank"),
            required_text("sex", "patient_sex_nonblank"),
            models.CheckConstraint(
                condition=Q(date_of_birth__lte=TruncDate(Now())),
                name="patient_dob_not_future",
            ),
            models.CheckConstraint(
                condition=Q(estimated_age_value__isnull=True, estimated_age_unit__isnull=True,
                            age_recorded_on__isnull=True)
                | Q(date_of_birth__isnull=True, estimated_age_value__isnull=False,
                    estimated_age_unit__isnull=False, age_recorded_on__isnull=False,
                    estimated_age_value__gte=0, estimated_age_unit__in=AGE_UNITS,
                    age_recorded_on__lte=TruncDate(Now())),
                name="patient_age_complete",
            ),
        ]


class ConsentRecord(Record):
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, db_index=False)
    purpose = models.CharField(max_length=40, choices=choices(PURPOSES))
    decision = models.CharField(max_length=15, choices=choices(DECISIONS))
    consent_method = models.CharField(max_length=25, choices=choices(METHODS))
    policy_version = models.CharField(max_length=30)
    language_code = models.CharField(max_length=35)
    given_by = models.CharField(max_length=20, choices=choices(RESPONDENTS), default="PATIENT")
    representative_name = models.CharField(max_length=150, null=True, blank=True)
    effective_at = models.DateTimeField()
    expires_at = models.DateTimeField(null=True, blank=True)
    previous_record = models.OneToOneField("self", on_delete=models.PROTECT, null=True,
                                          blank=True, related_name="successor")
    revision = models.IntegerField()
    review_pending = models.BooleanField(default=False)

    class Meta:
        permissions = [("review_consent", "Review a conflicting withdrawal")]
        constraints = [
            models.UniqueConstraint(fields=["patient", "purpose", "revision"], name="consent_revision_key"),
            models.CheckConstraint(condition=Q(purpose__in=PURPOSES), name="consent_purpose_valid"),
            models.CheckConstraint(condition=Q(decision__in=DECISIONS), name="consent_decision_valid"),
            models.CheckConstraint(condition=Q(consent_method__in=METHODS), name="consent_method_valid"),
            models.CheckConstraint(condition=Q(given_by__in=RESPONDENTS), name="consent_respondent_valid"),
            models.CheckConstraint(
                condition=Q(given_by="PATIENT") | Q(representative_name__isnull=False,
                                                    representative_name__regex=r"\S"),
                name="guardian_name_required",
            ),
            models.CheckConstraint(condition=Q(expires_at__gt=F("effective_at")), name="consent_expiry_valid"),
            models.CheckConstraint(condition=Q(review_pending=False) | Q(decision="WITHDRAWN"),
                                   name="consent_hold_withdrawal"),
            models.CheckConstraint(
                condition=Q(revision=1, previous_record__isnull=True)
                | Q(revision__gt=1, previous_record__isnull=False), name="consent_predecessor_required",
            ),
            required_text("policy_version", "consent_policy_required"),
            required_text("language_code", "consent_language_required"),
        ]

    @classmethod
    def permits(cls, patient, purpose):
        current = cls.objects.filter(patient=patient, purpose=purpose).order_by("-revision").first()
        now = timezone.now()
        return bool(current and not current.review_pending and current.decision == "GRANTED"
                    and current.effective_at <= now and (not current.expires_at or current.expires_at > now))


class Encounter(MutableRecord):
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT, db_index=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, db_index=False)
    encounter_type = models.CharField(max_length=25, choices=choices(VISITS), default="OPD")
    registration_mode = models.CharField(max_length=25, choices=choices(MODES), default="SELF")
    assisted_by = models.ForeignKey(StaffMembership, on_delete=models.PROTECT, null=True, blank=True)
    status = models.CharField(max_length=25, choices=choices(STATES), default="OPEN")
    opened_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)
    age_value = models.SmallIntegerField(null=True, blank=True)
    age_unit = models.CharField(max_length=10, choices=choices(AGE_UNITS), null=True, blank=True)
    age_source = models.CharField(max_length=20, null=True, blank=True)

    class Meta(MutableRecord.Meta):
        indexes = [
            models.Index(fields=["patient", "-opened_at"]),
            models.Index(fields=["facility", "status", "opened_at"]),
        ]
        constraints = MutableRecord.Meta.constraints + [
            models.CheckConstraint(condition=Q(encounter_type__in=VISITS), name="encounter_type_valid"),
            models.CheckConstraint(condition=Q(registration_mode__in=MODES), name="encounter_mode_valid"),
            models.CheckConstraint(condition=Q(status__in=STATES), name="encounter_status_valid"),
            models.CheckConstraint(condition=Q(closed_at__gte=F("opened_at")), name="encounter_dates_valid"),
            models.CheckConstraint(
                condition=Q(age_value__isnull=True, age_unit__isnull=True)
                | Q(age_value__isnull=False, age_unit__isnull=False, age_value__gte=0, age_unit__in=AGE_UNITS),
                name="encounter_age_valid",
            ),
        ]
