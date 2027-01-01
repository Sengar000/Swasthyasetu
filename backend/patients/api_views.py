from django.db import transaction
from django.db.models import OuterRef, Q, Subquery
from django.utils import timezone
from rest_framework import exceptions
from rest_framework.response import Response

from facilities.access import allows_intake
from facilities.models import Facility
from facilities.views import identifier, page
from swasthyasetu.api import GeneralLimit, Problem
from . import inputs
from .access import CARE, ScopedView, patient_decisions, require_care
from .consent import append_decision
from .models import PURPOSES, ConsentRecord, Encounter, Patient


def fields(row, names):
    return {key: getattr(row, key) for key in names.split()}


def profile(patient, status=200, **extra):
    data = fields(patient, "id facility_id patient_number full_name phone village date_of_birth "
                           "preferred_language sex version updated_at")
    for name in ("guardian_name", "guardian_phone"):
        if getattr(patient, name):
            data[name] = getattr(patient, name)
    if patient.estimated_age_value is not None:
        data["estimated_age"] = dict(value=patient.estimated_age_value,
                                     unit=patient.estimated_age_unit,
                                     recorded_on=patient.age_recorded_on)
    return Response(dict(data, account_linked=bool(patient.user_id), **extra), status=status,
                    headers={"ETag": f'"{patient.version}"'})


class SearchLimit(GeneralLimit):
    rate = "20/min"
    scope = "patient-search"


class RegisterLimit(SearchLimit):
    scope = "patient-register"


class Search(ScopedView):
    staff_only = True
    admin_permissions = {"POST": "view_patient"}
    throttle_classes = [GeneralLimit, SearchLimit]

    @transaction.atomic
    def post(self, request):
        query = self.body(inputs.Search)
        number = query.pop("page")
        if not (query.keys() & {"patient_number", "phone"} or
                ("full_name" in query and query.keys() & {"village", "date_of_birth"})):
            raise Problem(400, "SEARCH_TOO_BROAD", "Add a qualifying search field.")
        filters = {k + "__iexact" if k in ("full_name", "village") else k: v
                   for k, v in query.items()}
        if "full_name" in query:
            filters["full_name__iexact"] = " ".join(query["full_name"].split())
        now = timezone.now()
        latest = ConsentRecord.objects.filter(patient_id=OuterRef("pk"), purpose=CARE,
                                              facility=self.facility).order_by("-revision")
        allowed = latest.filter(decision="GRANTED", review_pending=False, effective_at__lte=now).filter(
            Q(expires_at=None) | Q(expires_at__gt=now))
        rows = self.patients.filter(**filters).alias(
            current_grant=Subquery(latest.values("id")[:1])
        ).filter(current_grant__in=Subquery(allowed.values("id")))
        start = (number - 1) * 10
        rows = list(rows.order_by("id")[start:start + 11])
        self.recheck_staff()
        self.event("PATIENT_SEARCHED", self.facility)
        request.session["duplicate_review"] = {
            "membership": str(self.member.pk),
            "versions": {str(p.pk): p.version for p in rows[:10]},
        }
        return Response({
            "results": [dict(fields(p, "id full_name patient_number"), match_type="POSSIBLE",
                             phone_masked="******" + p.phone[-4:] if p.phone and len(p.phone) >= 10 else None)
                        for p in rows[:10]],
            "pagination": dict(page=number, page_size=10, has_next=len(rows) > 10,
                               has_previous=number > 1),
        })


def duplicates(rows, data):
    match = Q(pk__in=[])
    if data.get("phone"):
        match |= Q(phone=data["phone"])
    for key in ("date_of_birth", "village"):
        if data.get(key):
            lookup = "village__iexact" if key == "village" else key
            match |= Q(full_name__iexact=data["full_name"], **{lookup: data[key]})
    return rows.filter(match)


class Register(ScopedView):
    staff_only = True
    admin_permissions = {"POST": "add_patient"}
    throttle_classes = [GeneralLimit, RegisterLimit]

    @transaction.atomic
    def post(self, request):
        data = self.body(inputs.Registration)
        grant = data.pop("registration_consent")
        review = data.pop("duplicate_review", None)
        # Serialize facility-local number allocation and duplicate checks.
        self.facility = Facility.objects.select_for_update(no_key=True).get(pk=self.facility.pk)
        self.recheck_staff()

        def create():
            matches = duplicates(self.patients, data)
            if review:
                search = request.session.get("duplicate_review", {})
                seen = search.get("versions", {})
                # Recheck the reviewed candidates under the same lock as withdrawals.
                candidates = list(matches.select_for_update().order_by("pk")[:11])
                if search.get("membership") != str(self.member.pk) or not candidates:
                    raise exceptions.PermissionDenied()
                for candidate in candidates:
                    if seen.get(str(candidate.pk)) != candidate.version:
                        raise exceptions.PermissionDenied()
                    require_care(candidate)
            elif matches.exists():
                raise Problem(409, "DUPLICATE_REVIEW_REQUIRED", "Check possible duplicates.")
            local = Patient.objects.filter(facility=self.facility)
            sequence = local.count() + 1
            prefix = self.facility.code[:18]
            while local.filter(patient_number=f"{prefix}-{sequence:04d}").exists():
                sequence += 1
            patient = Patient.objects.create(**data, facility=self.facility, created_by=request.user,
                                             patient_number=f"{prefix}-{sequence:04d}")
            if review:
                self.event("DUPLICATE_REVIEWED", patient, reason_code=review["reason_code"])
            append_decision(patient=patient, actor=request.user, membership=self.member,
                            request_id=request.request_id, purpose=CARE, expected_revision=0,
                            previous_record_id=None, **grant)
            self.event("PATIENT_CREATED", patient)
            return patient, 201

        status = self.once(create, data["id"])
        patient = self.patient(data["id"])
        # A registration receipt cannot grant access to subsequent edits.
        if patient.version > 1 and not allows_intake(self.member, "view_patient"):
            raise exceptions.PermissionDenied()
        initial = patient_decisions(patient).get(purpose=CARE, revision=1)
        return profile(patient, status, registration_consent_id=initial.pk)


class Detail(ScopedView):
    admin_permissions = {"GET": "view_patient", "PATCH": "change_patient"}

    @transaction.atomic
    def get(self, request, patient_id):
        patient = self.patient(identifier(patient_id))
        self.event("PATIENT_VIEWED", patient)
        if self.member and request.method == "GET":
            request.session["identity_review"] = [str(self.member.pk), patient_id, patient.version]
        return profile(patient)

    @transaction.atomic
    def patch(self, request, patient_id):
        patient = self.patient(identifier(patient_id))
        data = self.body(inputs.Profile)
        if not self.member and data.keys() - {"phone", "preferred_language"}:
            raise exceptions.PermissionDenied()
        tag = request.headers.get("If-Match")
        if tag is None:
            raise Problem(428, "VERSION_REQUIRED", "Provide the profile version.")

        def update():
            if tag != f'"{patient.version}"':
                raise Problem(412, "VERSION_CONFLICT", "Reload the patient profile.")
            if self.member and request.session.get("identity_review") != [
                    str(self.member.pk), patient_id, patient.version]:
                raise Problem(403, "PERMISSION_DENIED", "Review the patient profile first.")
            for field, value in data.items():
                setattr(patient, field, value)
            if patient.date_of_birth and patient.estimated_age_value is not None:
                raise exceptions.ValidationError()
            patient.save(update_fields=[*data, "updated_at"])
            self.event("PATIENT_UPDATED", patient, changed_fields=sorted(data))
            return patient, 200

        status = self.once(update, patient.pk, tag)
        # A successful receipt has a verified, quoted numeric precondition.
        if (self.member and patient.version > int(tag[1:-1]) + 1
                and not allows_intake(self.member, "view_patient")):
            raise exceptions.PermissionDenied()
        return profile(patient, status)


def decision_data(record, current, *, predecessor=False):
    data = fields(record, "id purpose decision policy_version given_by language_code consent_method "
                          "revision review_pending effective_at expires_at")
    if predecessor:
        data["previous_record_id"] = record.previous_record_id
    now = timezone.now()
    data["effective"] = bool(record.pk in current and record.decision == "GRANTED"
                             and not record.review_pending and record.effective_at <= now
                             and (not record.expires_at or record.expires_at > now))
    return data


class Consents(ScopedView):
    query_fields = ("history", "purpose", "page", "page_size")

    @transaction.atomic
    def get(self, request, patient_id):
        patient = self.patient(identifier(patient_id), care=False)
        rows = patient_decisions(patient)
        query = request.query_params
        if "purpose" in query:
            if query["purpose"] not in PURPOSES:
                raise Problem(400, "INVALID_CONSENT_PURPOSE", "Select a supported purpose.")
            rows = rows.filter(purpose=query["purpose"])
        current = list(rows.order_by("purpose", "-revision").distinct("purpose"))
        ids = {row.pk for row in current}
        history = query.get("history", "false")
        if history == "true":
            response = page(request, rows.order_by("-revision", "id"),
                            lambda row: decision_data(row, ids))
        elif history == "false" and not (set(query) & {"page", "page_size"}):
            response = Response({"results": [decision_data(row, ids) for row in current]})
        else:
            raise exceptions.ValidationError()
        self.event("CONSENTS_VIEWED", patient)
        return response

    @transaction.atomic
    def post(self, request, patient_id):
        patient = self.patient(identifier(patient_id), care=False)
        data = self.body(inputs.Decision)
        if request.query_params:
            raise exceptions.ValidationError()
        if not self.member and data["consent_method"] != "TAP":
            raise exceptions.PermissionDenied()

        def decide():
            return append_decision(patient=patient, actor=request.user, membership=self.member,
                                   request_id=request.request_id, **data)

        status = self.once(decide, data["record_id"])
        rows = patient_decisions(patient).filter(purpose=data["purpose"])
        record = rows.get(pk=data["record_id"])
        latest = rows.order_by("-revision").first()
        return Response(decision_data(record, {latest.pk}, predecessor=True), status=status)


def snapshot(patient):
    birth = patient.date_of_birth
    if birth:
        today = timezone.localdate()
        months = (today.year - birth.year) * 12 + today.month - birth.month - (today.day < birth.day)
        if months >= 12:
            value, unit = months // 12, "YEARS"
        elif months:
            value, unit = months, "MONTHS"
        else:
            value, unit = (today - birth).days, "DAYS"
        return dict(age_value=value, age_unit=unit, age_source="DATE_OF_BIRTH")
    if patient.estimated_age_value is not None:
        return dict(age_value=patient.estimated_age_value, age_unit=patient.estimated_age_unit,
                    age_source="ESTIMATED")
    return {}


def visit_response(visit, status):
    data = fields(visit, "id patient_id encounter_type registration_mode status version opened_at closed_at")
    data["age_snapshot"] = (None if visit.age_value is None else
                            dict(value=visit.age_value, unit=visit.age_unit, source=visit.age_source))
    if status == 200:
        data["available_actions"] = ["VIEW_CONSENTS"]
    return Response(data, status=status, headers={"ETag": f'"{visit.version}"'})


class OpenVisit(ScopedView):
    @transaction.atomic
    def post(self, request):
        data = self.body(inputs.Visit)
        patient = self.patient(data["patient_id"])
        if data["registration_mode"] != ("STAFF_ASSISTED" if self.member else "SELF"):
            raise exceptions.PermissionDenied()
        visits = Encounter.objects.filter(patient=patient, facility=self.facility)

        def create():
            if visits.filter(status__in=("OPEN", "AWAITING_REVIEW", "QUEUED", "IN_CONSULTATION")).exists():
                raise Problem(409, "ENCOUNTER_REVIEW_REQUIRED", "Check the existing open visit.")
            visit = Encounter.objects.create(**data, **snapshot(patient), facility=self.facility,
                                             created_by=request.user, assisted_by=self.member)
            self.event("ENCOUNTER_CREATED", visit)
            return visit, 201

        status = self.once(create, data["id"])
        return visit_response(visits.get(pk=data["id"]), status)


class VisitDetail(ScopedView):
    @transaction.atomic
    def get(self, request, encounter_id):
        visits = Encounter.objects.filter(facility=self.facility, pk=identifier(encounter_id),
                                          patient__in=self.patients)
        patient_id = visits.values_list("patient_id", flat=True).first()
        if not patient_id:
            raise exceptions.NotFound()
        self.patient(patient_id)
        visit = visits.filter(patient_id=patient_id).first()
        if not visit:
            raise exceptions.NotFound()
        self.event("ENCOUNTER_VIEWED", visit)
        return visit_response(visit, 200)
