"""Enforce scope and the consent chain even for writes outside Model.save()."""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("facilities", "0002_record_guards"),
        ("audit", "0002_record_guards"),
        ("patients", "0001_initial"),
    ]
    operations = [
        migrations.RunSQL(
            """
            ALTER TABLE patients_encounter ADD CONSTRAINT encounter_patient_scope
                FOREIGN KEY (patient_id, facility_id) REFERENCES patients_patient(id, facility_id);
            ALTER TABLE patients_encounter ADD CONSTRAINT encounter_assistant_scope
                FOREIGN KEY (assisted_by_id, facility_id) REFERENCES facilities_staffmembership(id, facility_id);
            ALTER TABLE patients_consentrecord ADD CONSTRAINT consent_patient_scope
                FOREIGN KEY (patient_id, facility_id) REFERENCES patients_patient(id, facility_id);

            CREATE TRIGGER patient_version BEFORE UPDATE ON patients_patient
                FOR EACH ROW EXECUTE FUNCTION ss_bump_version();
            CREATE TRIGGER encounter_version BEFORE UPDATE ON patients_encounter
                FOR EACH ROW EXECUTE FUNCTION ss_bump_version();
            CREATE TRIGGER patient_scope BEFORE UPDATE ON patients_patient
                FOR EACH ROW WHEN (OLD.facility_id IS DISTINCT FROM NEW.facility_id)
                EXECUTE FUNCTION ss_reject_change();
            CREATE TRIGGER encounter_scope BEFORE UPDATE ON patients_encounter
                FOR EACH ROW WHEN ((OLD.patient_id, OLD.facility_id)
                    IS DISTINCT FROM (NEW.patient_id, NEW.facility_id))
                EXECUTE FUNCTION ss_reject_change();
            CREATE TRIGGER consent_history BEFORE UPDATE OR DELETE ON patients_consentrecord
                FOR EACH ROW EXECUTE FUNCTION ss_reject_change();

            CREATE FUNCTION ss_check_predecessor() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM patients_consentrecord p
                    WHERE p.id = NEW.previous_record_id AND p.patient_id = NEW.patient_id
                        AND p.purpose = NEW.purpose AND p.revision = NEW.revision - 1
                        AND (NOT p.review_pending OR NEW.decision = 'WITHDRAWN')
                        AND (NOT p.review_pending OR NEW.review_pending OR EXISTS (
                            SELECT 1 FROM audit_auditlog a
                            WHERE a.action = 'CONSENT_REVIEWED' AND a.outcome = 'SUCCESS'
                              AND a.entity_type = 'ConsentRecord' AND a.entity_id = NEW.id::text
                              AND a.facility_id = NEW.facility_id AND a.actor_user_id = NEW.created_by_id
                              AND a.actor_membership_id IS NOT NULL
                        ))
                ) THEN
                    RAISE EXCEPTION 'Invalid consent predecessor or pending withdrawal'
                        USING ERRCODE = '23514';
                END IF;
                RETURN NEW;
            END $$;
            CREATE TRIGGER consent_chain BEFORE INSERT ON patients_consentrecord
                FOR EACH ROW WHEN (NEW.previous_record_id IS NOT NULL)
                EXECUTE FUNCTION ss_check_predecessor();
            """,
            """
            DROP TRIGGER consent_chain ON patients_consentrecord;
            DROP FUNCTION ss_check_predecessor();
            DROP TRIGGER consent_history ON patients_consentrecord;
            DROP TRIGGER encounter_scope ON patients_encounter;
            DROP TRIGGER patient_scope ON patients_patient;
            DROP TRIGGER encounter_version ON patients_encounter;
            DROP TRIGGER patient_version ON patients_patient;
            ALTER TABLE patients_consentrecord DROP CONSTRAINT consent_patient_scope;
            ALTER TABLE patients_encounter DROP CONSTRAINT encounter_assistant_scope;
            ALTER TABLE patients_encounter DROP CONSTRAINT encounter_patient_scope;
            """,
        ),
    ]
