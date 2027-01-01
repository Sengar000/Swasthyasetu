"""Strict Phase 2 JSON inputs. Never accept server-owned fields."""

from django.utils import timezone
from rest_framework import serializers as s

from facilities.views import identifier
from .models import AGE_UNITS, DECISIONS, METHODS, PURPOSES, RESPONDENTS


class Input(s.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict) or data.keys() - self.fields.keys():
            raise s.ValidationError({"non_field_errors": ["Unexpected fields."]})
        for key, value in data.items():
            field = self.fields[key]
            if value is None or isinstance(field, Input):
                continue
            expected = int if isinstance(field, s.IntegerField) else str
            if type(value) is not expected:
                raise s.ValidationError({key: ["Invalid field type."]})
        return super().to_internal_value(data)


class ID(s.Field):
    def to_internal_value(self, data):
        value = identifier(data)
        if str(value) != data.lower():
            raise s.ValidationError("Expected UUIDv4.")
        return value


class PastDate(s.DateField):
    def to_internal_value(self, data):
        date = super().to_internal_value(data)
        if date > timezone.localdate() or data != date.isoformat():
            raise s.ValidationError("Invalid date.")
        return date


def phone(**kwargs):
    return s.RegexField(r"^\+?[0-9]{10,15}$", required=False, **kwargs)


def language(**kwargs):
    return s.RegexField(r"^(?:[A-Za-z]{2,8}|[xX](?=-))(?:-[a-zA-Z0-9]{1,8})*$",
                        max_length=35, **kwargs)


class Search(Input):
    patient_number = s.CharField(max_length=30, required=False)
    phone = phone()
    full_name = s.CharField(max_length=150, required=False)
    village = s.CharField(max_length=120, required=False)
    date_of_birth = PastDate(required=False)
    page = s.IntegerField(min_value=1, max_value=2**31-1, default=1)


class Estimate(Input):
    value = s.IntegerField(min_value=0, max_value=32767)
    unit = s.ChoiceField(AGE_UNITS)
    recorded_on = PastDate()


class Profile(Input):
    full_name = s.CharField(max_length=150, required=False)
    date_of_birth = PastDate(required=False, allow_null=True)
    estimated_age = Estimate(required=False, allow_null=True)
    sex = s.ChoiceField(("UNKNOWN", "MALE", "FEMALE", "OTHER"), required=False)
    guardian_phone = phone(allow_null=True)
    phone = phone(allow_null=True)
    preferred_language = language(required=False, allow_null=True)
    village = s.CharField(max_length=120, required=False, allow_null=True)
    guardian_name = s.CharField(max_length=150, required=False, allow_null=True)

    def validate(self, data):
        if not data or (data.get("date_of_birth") and data.get("estimated_age")):
            raise s.ValidationError("Check profile.")
        if "full_name" in data:
            data["full_name"] = " ".join(data["full_name"].split())
        if "estimated_age" in data:
            age = data.pop("estimated_age") or {}
            data.update(estimated_age_value=age.get("value"), estimated_age_unit=age.get("unit"),
                        age_recorded_on=age.get("recorded_on"))
        return data


class Grant(Input):
    decision = s.ChoiceField(("GRANTED",))
    consent_method = s.ChoiceField(METHODS)
    policy_version = s.ChoiceField(("demo-1",))
    language_code = language()
    given_by = s.ChoiceField(RESPONDENTS)
    representative_name = s.CharField(max_length=150, required=False)

    def validate(self, data):
        # A supplied name alone cannot establish guardian authority.
        if (data["given_by"] != "PATIENT" or "representative_name" in data
                or data["consent_method"] == "GUARDIAN_CONFIRMATION"):
            raise s.ValidationError("Verified representative required.")
        return data


class Decision(Grant):
    id = ID(source="record_id")
    purpose = s.ChoiceField(PURPOSES)
    decision = s.ChoiceField(DECISIONS)
    expected_revision = s.IntegerField(min_value=0, max_value=2**31-1)
    previous_record_id = ID(allow_null=True)


class Review(Input):
    decision = s.ChoiceField(("DISTINCT_PERSON",))
    reason_code = s.ChoiceField(("SHARED_FAMILY_DETAILS",))


class Registration(Profile):
    id = ID()
    full_name = s.CharField(max_length=150)
    registration_consent = Grant()
    duplicate_review = Review(required=False)


class Visit(Input):
    id = ID()
    patient_id = ID()
    encounter_type = s.ChoiceField(("OPD", "REMOTE"))
    registration_mode = s.ChoiceField(("SELF", "STAFF_ASSISTED", "ASHA_ASSISTED"))
