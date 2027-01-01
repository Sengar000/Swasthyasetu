"""Transactional receipt primitive. Call only after authenticating and authorizing scope."""
import hmac
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from .models import AuditLog


def record_once(*, facility, actor, membership, operation_id, request_id,
                method, path, payload, keys, key_version, write, preconditions=None):
    """Return (receipt, replayed). The caller must reauthorize any result projection.

    keys is an environment-backed mapping of versions to secret bytes.
    write() performs database work only, including the business audit event,
    and returns (result model, status). Never pass raw audio or credentials.
    """
    if not actor.is_active or not facility.is_active:
        raise PermissionDenied
    if membership and (membership.user_id != actor.pk or membership.facility_id != facility.pk
                       or not membership.is_current()):
        raise PermissionDenied
    if operation_id == request_id:
        raise ValidationError("Use separate operation and request IDs.")

    scope = dict(facility=facility, actor_user=actor, action="OPERATION_RECEIPT",
                 operation_id=operation_id)
    normalized = json.dumps(
        [method.upper(), path, str(membership.pk) if membership else None, preconditions, payload],
        sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode()

    def fingerprint(version):
        if not keys.get(version):
            raise ValidationError("Fingerprint key unavailable. Review required.")
        return hmac.digest(keys[version], normalized, "sha256").hex()

    def replay(receipt):
        if not hmac.compare_digest(receipt.request_fingerprint, fingerprint(receipt.fingerprint_key_version)):
            raise ValidationError("Operation key reused with different input.", code="IDEMPOTENCY_KEY_REUSED")
        return receipt, True

    existing = AuditLog.objects.filter(**scope).first()
    if existing:
        return replay(existing)
    digest = fingerprint(key_version)
    try:
        with transaction.atomic():
            existing = AuditLog.objects.filter(**scope).first()
            if existing:
                return replay(existing)
            result, status = write()
            if getattr(result, "facility_id", facility.pk) != facility.pk:
                raise PermissionDenied
            receipt = AuditLog.objects.create(
                **scope, request_id=request_id, actor_membership=membership,
                request_fingerprint=digest, fingerprint_key_version=key_version,
                entity_type=result._meta.object_name, entity_id=str(result.pk), result_status=status,
            )
            return receipt, False
    except (IntegrityError, ValidationError):
        # The other transaction may have won a domain constraint or receipt race.
        winner = AuditLog.objects.filter(**scope).first()
        if winner:
            return replay(winner)
        raise
