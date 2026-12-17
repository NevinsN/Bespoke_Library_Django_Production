"""Rules from library/models.py that Django's constraints can't express."""

from django.db import migrations

# A standalone book has no series_id, and Postgres then skips this check.
SAME_OWNER = """
ALTER TABLE library_manuscript
    ADD CONSTRAINT manuscript_owner_matches_series
    FOREIGN KEY (series_id, owner_id) REFERENCES library_series (id, owner_id)
    DEFERRABLE INITIALLY DEFERRED;
"""
SAME_OWNER_UNDO = """
ALTER TABLE library_manuscript DROP CONSTRAINT manuscript_owner_matches_series;
"""

OWN_REVISION = """
ALTER TABLE library_chapter
    ADD CONSTRAINT chapter_current_revision_is_its_own
    FOREIGN KEY (current_revision_id, id) REFERENCES library_chapterrevision (id, chapter_id)
    DEFERRABLE INITIALLY DEFERRED;
"""
OWN_REVISION_UNDO = """
ALTER TABLE library_chapter DROP CONSTRAINT chapter_current_revision_is_its_own;
"""

# Deleting is still allowed, because deleted books are erased after 30 days.
# The error never quotes the row, which would put manuscript text in the logs.
NEVER_EDITED = """
CREATE FUNCTION library_refuse_revision_edit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'revision_never_edited: add a new revision instead'
        USING ERRCODE = 'check_violation';
END;
$$;

CREATE TRIGGER revision_never_edited
    BEFORE UPDATE ON library_chapterrevision
    FOR EACH ROW EXECUTE FUNCTION library_refuse_revision_edit();
"""
NEVER_EDITED_UNDO = """
DROP TRIGGER revision_never_edited ON library_chapterrevision;
DROP FUNCTION library_refuse_revision_edit();
"""


class Migration(migrations.Migration):
    dependencies = [("library", "0001_initial")]

    operations = [
        migrations.RunSQL(SAME_OWNER, SAME_OWNER_UNDO),
        migrations.RunSQL(OWN_REVISION, OWN_REVISION_UNDO),
        migrations.RunSQL(NEVER_EDITED, NEVER_EDITED_UNDO),
    ]
