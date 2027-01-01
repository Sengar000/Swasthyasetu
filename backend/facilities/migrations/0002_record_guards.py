"""Shared PostgreSQL guards used by the Phase 2 applications."""
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("facilities", "0001_initial")]
    operations = [
        migrations.RunSQL(
            """
            CREATE FUNCTION ss_bump_version() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                NEW.version := OLD.version + 1;
                NEW.updated_at := statement_timestamp();
                RETURN NEW;
            END $$;

            CREATE FUNCTION ss_reject_change() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'Protected history or identity in %', TG_TABLE_NAME
                    USING ERRCODE = '23514';
            END $$;

            CREATE TRIGGER facility_version BEFORE UPDATE ON facilities_facility
                FOR EACH ROW EXECUTE FUNCTION ss_bump_version();
            CREATE TRIGGER staff_version BEFORE UPDATE ON facilities_staffmembership
                FOR EACH ROW EXECUTE FUNCTION ss_bump_version();
            CREATE TRIGGER staff_identity BEFORE UPDATE ON facilities_staffmembership
                FOR EACH ROW WHEN ((OLD.facility_id, OLD.user_id, OLD.role)
                    IS DISTINCT FROM (NEW.facility_id, NEW.user_id, NEW.role))
                EXECUTE FUNCTION ss_reject_change();
            """,
            """
            DROP TRIGGER staff_identity ON facilities_staffmembership;
            DROP TRIGGER staff_version ON facilities_staffmembership;
            DROP TRIGGER facility_version ON facilities_facility;
            DROP FUNCTION ss_reject_change();
            DROP FUNCTION ss_bump_version();
            """,
        ),
    ]
