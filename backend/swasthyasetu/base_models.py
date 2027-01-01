"""Shared fields for the approved B and M groups."""
import uuid

from django.db import models
from django.db.models import Q


class Record(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


class MutableRecord(Record):
    updated_at = models.DateTimeField(auto_now=True)
    version = models.BigIntegerField(default=1, editable=False)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(condition=Q(version__gte=1), name="%(class)s_version_positive"),
        ]

    def save(self, *args, **kwargs):
        # PostgreSQL advances both fields even on bulk updates.
        updating = not self._state.adding
        super().save(*args, **kwargs)
        if updating:
            self.refresh_from_db(fields=["version", "updated_at"])


def required_text(field, name):
    return models.CheckConstraint(condition=Q(**{field + "__regex": r"\S"}), name=name)
