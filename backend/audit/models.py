from uuid import uuid4

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from facilities.models import Facility, StaffMembership
from swasthyasetu.base_models import Record, required_text


class AuditLog(Record):
    facility = models.ForeignKey(Facility, on_delete=models.PROTECT, null=True, blank=True, db_index=False)
    actor_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, blank=True, db_index=False)
    actor_membership = models.ForeignKey(StaffMembership, on_delete=models.PROTECT, null=True, blank=True)
    actor_type = models.CharField(max_length=20, default="USER")
    action = models.CharField(max_length=60)
    entity_type = models.CharField(max_length=60)
    entity_id = models.CharField(max_length=64, null=True, blank=True)
    request_id = models.UUIDField(default=uuid4, db_index=True)
    operation_id = models.UUIDField(null=True, blank=True)
    request_fingerprint = models.CharField(max_length=64, null=True, blank=True)
    fingerprint_key_version = models.CharField(max_length=24, null=True, blank=True)
    result_status = models.SmallIntegerField(null=True, blank=True)
    outcome = models.CharField(max_length=20, default="SUCCESS")
    metadata = models.JSONField(default=dict, blank=True)
    occurred_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [
            models.Index(fields=["facility", "-occurred_at"]),
            models.Index(fields=["actor_user", "-occurred_at"]),
            models.Index(fields=["entity_type", "entity_id", "-occurred_at"]),
        ]
        constraints = [
            required_text("action", "audit_action_required"),
            required_text("entity_type", "audit_entity_required"),
            required_text("outcome", "audit_outcome_required"),
            models.CheckConstraint(
                condition=Q(actor_type="USER", actor_user__isnull=False)
                | Q(actor_type="SYSTEM", actor_membership__isnull=True)
                | Q(actor_type="ANONYMOUS", actor_user__isnull=True, actor_membership__isnull=True),
                name="audit_actor_valid",
            ),
            models.CheckConstraint(condition=Q(actor_membership__isnull=True) | Q(facility__isnull=False),
                                   name="audit_staff_scoped"),
            models.UniqueConstraint(fields=["facility", "actor_user", "operation_id"],
                                    condition=Q(action="OPERATION_RECEIPT"), name="audit_operation_scope"),
            models.CheckConstraint(
                condition=Q(action="OPERATION_RECEIPT", outcome="SUCCESS", facility__isnull=False,
                            actor_user__isnull=False, operation_id__isnull=False, entity_id__isnull=False,
                            entity_id__regex=r"\S", request_fingerprint__isnull=False,
                            request_fingerprint__regex=r"^[0-9a-f]{64}$",
                            fingerprint_key_version__isnull=False, fingerprint_key_version__regex=r"\S",
                            result_status__isnull=False, result_status__in=(200, 201, 202, 204))
                & ~Q(operation_id=F("request_id"))
                | (~Q(action="OPERATION_RECEIPT") & Q(operation_id__isnull=True,
                    request_fingerprint__isnull=True, fingerprint_key_version__isnull=True,
                    result_status__isnull=True)),
                name="audit_receipt_shape",
            ),
        ]
