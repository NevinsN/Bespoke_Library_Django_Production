import pytest
from django.core.management import CommandError, call_command

from access.models import Grant
from accounts.models import User
from library.models import Chapter, ChapterRevision, ChapterStatus, Draft, Manuscript, Series

pytestmark = pytest.mark.django_db


def test_seed_data_creates_expected_users_and_content_cases():
    call_command("seed_data")

    assert User.objects.filter(is_staff=True).count() == 1
    assert User.objects.filter(is_author=True).count() == 2
    assert User.objects.filter(is_staff=False, is_author=False).count() == 3

    author_1 = User.objects.get(username="seed_author_1")
    author_2 = User.objects.get(username="seed_author_2")

    # Both authors have a series named "Clockwork Tide".
    assert Series.objects.filter(name="Clockwork Tide").count() == 2
    clockwork_a1 = Series.objects.get(owner=author_1, name="Clockwork Tide")
    assert clockwork_a1.manuscripts.count() == 2

    # A series literally named "Standalone" is still a real series (roadmap D7).
    fake_standalone = Series.objects.get(owner=author_1, name="Standalone")
    assert fake_standalone.manuscripts.count() == 1
    assert not fake_standalone.manuscripts.get().is_standalone

    # Real standalone books have no series, across both authors.
    assert Manuscript.objects.filter(owner=author_1, series__isnull=True).count() == 2
    assert Manuscript.objects.filter(owner=author_2, series__isnull=True).count() == 1

    # Draft states: public and force-hidden are represented.
    assert Draft.objects.filter(is_public=True).exists()
    assert Draft.objects.filter(is_public=False).exists()
    assert Draft.objects.filter(force_hidden_at__isnull=False).exists()

    # Chapter states: hidden, upcoming and published are all represented.
    statuses = set(Chapter.objects.values_list("status", flat=True))
    assert statuses == {
        ChapterStatus.HIDDEN,
        ChapterStatus.UPCOMING,
        ChapterStatus.PUBLISHED,
    }

    # Every chapter points to a current revision with a computed word count.
    for chapter in Chapter.objects.select_related("current_revision"):
        assert chapter.current_revision is not None
        assert chapter.current_revision.word_count > 0

    # At least one chapter has revision history.
    assert ChapterRevision.objects.filter(number=2).exists()

    # Grants cover series, manuscript, draft, co-author, and revoked cases.
    assert Grant.objects.filter(series__isnull=False, revoked_at__isnull=True).count() == 2
    assert Grant.objects.filter(manuscript__isnull=False, revoked_at__isnull=True).count() == 2
    assert Grant.objects.filter(draft__isnull=False, revoked_at__isnull=True).count() == 1
    assert Grant.objects.filter(revoked_at__isnull=False).count() == 1


def test_seed_data_is_idempotent():
    call_command("seed_data")
    counts = (
        User.objects.count(),
        Series.objects.count(),
        Manuscript.objects.count(),
        Draft.objects.count(),
        Chapter.objects.count(),
        ChapterRevision.objects.count(),
        Grant.objects.count(),
    )

    call_command("seed_data")
    assert counts == (
        User.objects.count(),
        Series.objects.count(),
        Manuscript.objects.count(),
        Draft.objects.count(),
        Chapter.objects.count(),
        ChapterRevision.objects.count(),
        Grant.objects.count(),
    )


def test_seed_data_refuses_non_local_database(settings, monkeypatch):
    monkeypatch.setitem(settings.DATABASES["default"], "HOST", "db.example.com")

    with pytest.raises(CommandError, match="local database"):
        call_command("seed_data")
    assert User.objects.count() == 0
    assert Manuscript.objects.count() == 0
