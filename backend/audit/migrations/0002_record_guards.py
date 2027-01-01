from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("facilities", "0002_record_guards"),
        ("audit", "0001_initial"),
    ]
    operations = [
        migrations.RunSQL(
            """
            ALTER TABLE audit_auditlog ADD CONSTRAINT audit_staff_scope
                FOREIGN KEY (actor_membership_id, facility_id)
                REFERENCES facilities_staffmembership(id, facility_id);
            -- Only structured Phase 2 audit identifiers and field names are allowed.
            ALTER TABLE audit_auditlog ADD CONSTRAINT audit_metadata_keys CHECK (
                jsonb_typeof(metadata) = 'object'
                AND metadata - ARRAY['expected_revision', 'submitted_predecessor',
                    'changed_fields', 'assisted_by_id', 'reason_code'] = '{}'::jsonb
                AND (metadata->>'expected_revision') ~ '^[0-9]+$'
                AND (metadata->>'submitted_predecessor') ~ '^[0-9a-f-]{36}$'
                AND (metadata->>'assisted_by_id') ~ '^[0-9a-f-]{36}$'
                AND (metadata->>'reason_code') ~ '^[A-Z_]{1,60}$'
                AND jsonb_typeof(metadata->'changed_fields') = 'array'
                AND (metadata->'changed_fields') <@ '["full_name","date_of_birth","estimated_age",
                  "estimated_age_value","estimated_age_unit","age_recorded_on","sex","phone",
                  "village","preferred_language","guardian_name","guardian_phone","is_active",
                  "archived_at","status","valid_from","valid_until"]'::jsonb
            );
            CREATE FUNCTION ss_check_actor() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM facilities_staffmembership
                    WHERE id = NEW.actor_membership_id AND user_id = NEW.actor_user_id
                ) THEN
                    RAISE EXCEPTION 'Mismatched audit actor' USING ERRCODE = '23514';
                END IF;
                RETURN NEW;
            END $$;
            CREATE TRIGGER audit_actor BEFORE INSERT ON audit_auditlog
                FOR EACH ROW WHEN (NEW.actor_membership_id IS NOT NULL)
                EXECUTE FUNCTION ss_check_actor();
            CREATE TRIGGER audit_history BEFORE UPDATE OR DELETE ON audit_auditlog
                FOR EACH ROW EXECUTE FUNCTION ss_reject_change();
            """,
            """
            DROP TRIGGER audit_history ON audit_auditlog;
            DROP TRIGGER audit_actor ON audit_auditlog;
            DROP FUNCTION ss_check_actor();
            ALTER TABLE audit_auditlog DROP CONSTRAINT audit_metadata_keys;
            ALTER TABLE audit_auditlog DROP CONSTRAINT audit_staff_scope;
            """,
        ),
    ]
