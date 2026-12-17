"""The content models' rules.

These write straight to the database without validation (create, update, SQL),
because task 2.1 is done when the database refuses bad data, not just the forms.
All titles and text are invented.
"""

import uuid

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models import ProtectedError, RestrictedError
from django.utils import timezone

from accounts.models import User
from library.models import (
    MAX_MARKDOWN_LENGTH,
    Chapter,
    ChapterRevision,
    ChapterStatus,
    Draft,
    Manuscript,
    Series,
    count_words,
)

pytestmark = pytest.mark.django_db


def refused(rule):
    """Expect the database to refuse the block, naming this rule."""
    return pytest.raises(IntegrityError, match=rule)


def end_of_transaction():
    """Run the checks that wait until commit. Tests never commit, so ask for them."""
    connection.check_constraints()


def sql(statement, *values):
    with connection.cursor() as cursor:
        cursor.execute(statement, values)


@pytest.fixture
def wren():
    return User.objects.create_user("Wren")


@pytest.fixture
def heron():
    return User.objects.create_user("Heron")


@pytest.fixture
def series(wren):
    return Series.objects.create(owner=wren, name="Nightfall")


@pytest.fixture
def book(series, wren):
    return Manuscript.objects.create(
        series=series, owner=wren, title="The Paper Lantern", pen_name="W. Reed"
    )


@pytest.fixture
def draft(book):
    return Draft.objects.create(manuscript=book, name="First draft")


@pytest.fixture
def chapter(draft):
    return Chapter.objects.create(draft=draft, title="Arrival", position=1)


@pytest.fixture
def revision(chapter, wren):
    return ChapterRevision.objects.create(
        chapter=chapter, number=1, markdown="The lantern went out.", created_by=wren
    )


# Series


def test_two_authors_can_use_the_same_series_name(series, heron):
    # The old app let only one author use a series name.
    Series.objects.create(owner=heron, name="Nightfall")
    assert Series.objects.filter(name="Nightfall").count() == 2


@pytest.mark.parametrize("name", ["Nightfall", "nightfall", "NIGHTFALL"])
def test_one_author_cannot_repeat_a_series_name(series, wren, name):
    with refused("series_name_unique_per_owner"), transaction.atomic():
        Series.objects.create(owner=wren, name=name)


def test_plain_sql_cannot_repeat_a_series_name(series, wren):
    with refused("series_name_unique_per_owner"), transaction.atomic():
        sql(
            "INSERT INTO library_series (id, created_at, owner_id, name) VALUES (%s, %s, %s, %s)",
            uuid.uuid4(),
            timezone.now(),
            wren.pk,
            "nightFALL",
        )


def test_renaming_cannot_repeat_a_series_name(series, wren):
    Series.objects.create(owner=wren, name="River Trilogy")
    other = Series.objects.create(owner=wren, name="Marsh")
    with refused("series_name_unique_per_owner"), transaction.atomic():
        Series.objects.filter(pk=other.pk).update(name="river trilogy")


def test_forms_get_a_readable_message_for_a_repeated_name(series, wren):
    with pytest.raises(ValidationError, match="already have a series with that name"):
        Series(owner=wren, name="nightfall").full_clean()


@pytest.mark.parametrize(
    "name", ["", " ", " Nightfall", "Nightfall ", "Nightfall\n", "\tNightfall"]
)
def test_series_names_cannot_be_blank_or_padded(wren, name):
    with refused("series_name_has_no_outer_spaces"), transaction.atomic():
        Series.objects.create(owner=wren, name=name)


@pytest.mark.parametrize(
    "name", ["X", "The River Trilogy", "Été", "Standalone Tales", "Standalones"]
)
def test_ordinary_series_names_are_accepted(wren, name):
    Series.objects.create(owner=wren, name=name).full_clean()


# Standalone books (D7)


@pytest.fixture
def loner(wren):
    return Manuscript.objects.create(owner=wren, title="Salt Road", pen_name="W. Reed")


@pytest.mark.parametrize("name", ["Standalone", "standalone", "sTANDALONE"])
def test_a_series_called_standalone_is_an_ordinary_series(wren, loner, name):
    named = Series(owner=wren, name=name)
    named.full_clean()
    named.save()
    inside = Manuscript.objects.create(series=named, owner=wren, title="In", pen_name="W. Reed")
    end_of_transaction()
    assert not inside.is_standalone
    assert loner.is_standalone
    assert list(named.manuscripts.all()) == [inside]


def test_a_series_can_be_renamed_to_standalone_and_back(book, series):
    for name in ("Standalone", "Nightfall"):
        series.name = name
        series.save()
        book.refresh_from_db()
        assert not book.is_standalone
        assert book.series.name == name


def test_two_authors_can_each_have_a_series_called_standalone(wren, heron):
    Series.objects.create(owner=wren, name="Standalone")
    Series.objects.create(owner=heron, name="Standalone")


def test_the_usual_name_rules_apply_to_standalone(wren):
    Series.objects.create(owner=wren, name="Standalone")
    with refused("series_name_unique_per_owner"), transaction.atomic():
        Series.objects.create(owner=wren, name="standalone")


def test_finding_a_series_from_its_book_matches_nothing_for_standalone(book, series, loner):
    assert list(Series.objects.filter(manuscripts=book)) == [series]
    assert not Series.objects.filter(manuscripts=loner).exists()


def test_a_book_without_a_series_is_standalone(loner, book):
    loner.refresh_from_db()
    assert loner.is_standalone
    assert not book.is_standalone


def test_forms_accept_a_standalone_book(wren):
    Manuscript(owner=wren, title="Salt Road", pen_name="W. Reed").full_clean()


def test_two_authors_can_each_have_standalone_books(loner, heron):
    # The old app let only one author have a "Standalone".
    theirs = Manuscript.objects.create(owner=heron, title="Salt Road", pen_name="H. Marsh")
    end_of_transaction()
    assert theirs.is_standalone and loner.is_standalone


def test_a_book_can_convert_to_standalone(book, chapter, revision):
    book.series = None
    book.save()
    end_of_transaction()
    book.refresh_from_db()
    assert book.is_standalone
    assert list(chapter.revisions.all()) == [revision]  # nothing inside is lost


def test_a_book_can_convert_to_a_new_series(loner, wren):
    loner.series = Series.objects.create(owner=wren, name="Salt Trilogy")
    loner.save()
    end_of_transaction()
    loner.refresh_from_db()
    assert (loner.is_standalone, loner.series.name) == (False, "Salt Trilogy")


def test_a_book_can_convert_to_an_existing_series(loner, series):
    loner.series = series
    loner.save()
    end_of_transaction()
    assert series.manuscripts.get() == loner


def test_a_book_can_convert_there_and_back(book, series):
    Manuscript.objects.filter(pk=book.pk).update(series=None)
    Manuscript.objects.filter(pk=book.pk).update(series=series)
    end_of_transaction()
    book.refresh_from_db()
    assert book.series == series


def test_a_standalone_book_cannot_convert_into_someone_elses_series(loner, heron):
    theirs = Series.objects.create(owner=heron, name="Marsh")
    with refused("manuscript_owner_matches_series"), transaction.atomic():
        Manuscript.objects.filter(pk=loner.pk).update(series=theirs)
        end_of_transaction()


def test_converting_one_book_leaves_the_rest_of_its_series(book, series, wren):
    other = Manuscript.objects.create(series=series, owner=wren, title="Two", pen_name="W. Reed")
    Manuscript.objects.filter(pk=book.pk).update(series=None)
    other.refresh_from_db()
    assert other.series == series


def test_a_series_can_be_deleted_once_its_books_are_standalone(book, series):
    Manuscript.objects.filter(pk=book.pk).update(series=None)
    series.delete()
    end_of_transaction()
    book.refresh_from_db()
    assert book.is_standalone


# Manuscripts


def test_a_book_cannot_join_someone_elses_series(series, heron):
    with refused("manuscript_owner_matches_series"), transaction.atomic():
        Manuscript.objects.create(series=series, owner=heron, title="Other", pen_name="H")
        end_of_transaction()


def test_a_book_cannot_move_to_someone_elses_series(book, heron):
    theirs = Series.objects.create(owner=heron, name="Marsh")
    with refused("manuscript_owner_matches_series"), transaction.atomic():
        Manuscript.objects.filter(pk=book.pk).update(series=theirs)
        end_of_transaction()


def test_a_series_cannot_change_owner_without_its_books(book, heron):
    with refused("manuscript_owner_matches_series"), transaction.atomic():
        Series.objects.filter(pk=book.series_id).update(owner=heron)
        end_of_transaction()


def test_a_series_can_change_owner_along_with_its_books(book, heron):
    Series.objects.filter(pk=book.series_id).update(owner=heron)
    Manuscript.objects.filter(pk=book.pk).update(owner=heron)
    end_of_transaction()


# Safe starting values


def test_new_drafts_are_private(book):
    expected = (False, True, False, True, None)
    draft = Draft(manuscript=book, name="Second draft")
    fields = (
        "is_public",
        "comments_enabled",
        "downloads_enabled",
        "visible_mark",
        "force_hidden_at",
    )
    assert tuple(getattr(draft, field) for field in fields) == expected  # before saving
    draft.save()
    assert Draft.objects.values_list(*fields).get(pk=draft.pk) == expected


def test_drafts_made_with_plain_sql_are_private(book):
    new = uuid.uuid4()
    sql(
        "INSERT INTO library_draft (id, created_at, manuscript_id, name) VALUES (%s, %s, %s, %s)",
        new,
        timezone.now(),
        book.pk,
        "Second draft",
    )
    draft = Draft.objects.get(pk=new)
    assert (
        draft.is_public,
        draft.comments_enabled,
        draft.downloads_enabled,
        draft.visible_mark,
    ) == (False, True, False, True)


def test_new_chapters_are_hidden(draft):
    assert Chapter(draft=draft).status == ChapterStatus.HIDDEN  # before saving
    chapter = Chapter.objects.create(draft=draft, title="Arrival", position=1)
    chapter.refresh_from_db()
    assert chapter.status == ChapterStatus.HIDDEN


def test_chapters_made_with_plain_sql_are_hidden(draft):
    new = uuid.uuid4()
    sql(
        "INSERT INTO library_chapter (id, created_at, draft_id, title, position)"
        " VALUES (%s, %s, %s, %s, %s)",
        new,
        timezone.now(),
        draft.pk,
        "Arrival",
        1,
    )
    assert Chapter.objects.get(pk=new).status == ChapterStatus.HIDDEN


# Chapters


def test_two_chapters_cannot_share_a_position(chapter):
    with refused("chapter_position_unique_per_draft"), transaction.atomic():
        Chapter.objects.create(draft=chapter.draft, title="Departure", position=1)
        end_of_transaction()


def test_two_drafts_can_each_have_a_first_chapter(chapter, book):
    second = Draft.objects.create(manuscript=book, name="Second draft")
    Chapter.objects.create(draft=second, title="Arrival", position=1)
    end_of_transaction()


def test_two_chapters_can_swap_places(chapter):
    other = Chapter.objects.create(draft=chapter.draft, title="Departure", position=2)
    Chapter.objects.filter(pk=chapter.pk).update(position=2)
    Chapter.objects.filter(pk=other.pk).update(position=1)
    end_of_transaction()
    titles = chapter.draft.chapters.order_by("position").values_list("title", flat=True)
    assert list(titles) == ["Departure", "Arrival"]


@pytest.mark.django_db(transaction=True)
def test_a_repeated_position_cannot_be_committed(chapter):
    # The only test that really commits, to prove the delayed check runs by itself.
    with refused("chapter_position_unique_per_draft"), transaction.atomic():
        Chapter.objects.create(draft=chapter.draft, title="Departure", position=1)
    assert Chapter.objects.count() == 1


def test_a_position_cannot_be_negative(draft):
    with refused("position"), transaction.atomic():
        Chapter.objects.create(draft=draft, title="Prologue", position=-1)


@pytest.mark.parametrize("status", ["public", "HIDDEN", ""])
def test_unknown_statuses_are_refused(chapter, status):
    with refused("chapter_status_is_known"), transaction.atomic():
        Chapter.objects.filter(pk=chapter.pk).update(status=status)


@pytest.mark.parametrize("status", ChapterStatus.values)
def test_every_known_status_is_accepted(chapter, status):
    Chapter.objects.filter(pk=chapter.pk).update(status=status)


def test_a_chapter_can_show_its_own_revision(chapter, revision):
    chapter.current_revision = revision
    chapter.save()
    end_of_transaction()


def test_a_chapter_cannot_show_another_chapters_revision(chapter, revision):
    other = Chapter.objects.create(draft=chapter.draft, title="Departure", position=2)
    with refused("chapter_current_revision_is_its_own"), transaction.atomic():
        Chapter.objects.filter(pk=other.pk).update(current_revision=revision)
        end_of_transaction()


# Revisions


def test_a_revision_number_cannot_repeat(revision, wren):
    with refused("revision_number_unique_per_chapter"), transaction.atomic():
        ChapterRevision.objects.create(
            chapter=revision.chapter, number=1, markdown="Again.", created_by=wren
        )


def test_two_chapters_can_each_have_a_first_revision(revision, wren):
    other = Chapter.objects.create(draft=revision.chapter.draft, title="Departure", position=2)
    ChapterRevision.objects.create(chapter=other, number=1, markdown="Away.", created_by=wren)


def test_revision_numbers_start_at_1(chapter, wren):
    with refused("revision_number_starts_at_1"), transaction.atomic():
        ChapterRevision.objects.create(chapter=chapter, number=0, markdown="x", created_by=wren)


def test_a_chapter_has_a_size_limit(chapter, wren):
    longest = "x" * MAX_MARKDOWN_LENGTH
    ChapterRevision.objects.create(chapter=chapter, number=1, markdown=longest, created_by=wren)
    with refused("revision_markdown_not_too_long"), transaction.atomic():
        ChapterRevision.objects.create(
            chapter=chapter, number=2, markdown=longest + "x", created_by=wren
        )


@pytest.mark.parametrize(
    "change",
    [
        {"markdown": "Rewritten."},
        {"word_count": 99},
        {"number": 2},
        {"created_at": timezone.now()},
    ],
)
def test_revisions_cannot_be_edited(revision, change):
    with refused("revision_never_edited"), transaction.atomic():
        ChapterRevision.objects.filter(pk=revision.pk).update(**change)


def test_saving_a_revision_again_is_refused(revision):
    revision.markdown = "Rewritten."
    with refused("revision_never_edited"), transaction.atomic():
        revision.save()


def test_a_revision_cannot_move_to_another_chapter(revision):
    other = Chapter.objects.create(draft=revision.chapter.draft, title="Departure", position=2)
    with refused("revision_never_edited"), transaction.atomic():
        ChapterRevision.objects.filter(pk=revision.pk).update(chapter=other)


def test_refusing_an_edit_does_not_quote_the_text(revision):
    with refused("revision_never_edited") as caught, transaction.atomic():
        ChapterRevision.objects.filter(pk=revision.pk).update(markdown="Secret ending.")
    assert "lantern" not in str(caught.value)
    assert "Secret" not in str(caught.value)


def test_a_change_is_a_new_revision(chapter, revision, wren):
    second = ChapterRevision.objects.create(
        chapter=chapter, number=2, markdown="The lantern stayed lit.", created_by=wren
    )
    chapter.current_revision = second
    chapter.save()
    revision.refresh_from_db()
    assert revision.markdown == "The lantern went out."


@pytest.mark.parametrize(
    ("markdown", "words"),
    [
        ("", 0),
        ("The lantern went out.", 4),
        ("# Chapter One\n\n* * *\n\n**Night** fell", 4),
        ("don't well-worn", 2),
        ("Être là", 2),
        ("- - -", 0),
    ],
)
def test_words_are_counted(markdown, words):
    assert count_words(markdown) == words


def test_a_revision_saves_its_word_count(revision):
    revision.refresh_from_db()
    assert revision.word_count == 4


# Deleting


def test_the_current_revision_cannot_be_deleted_alone(chapter, revision):
    chapter.current_revision = revision
    chapter.save()
    with pytest.raises(RestrictedError):
        revision.delete()


@pytest.mark.parametrize("what", ["book", "draft", "chapter"])
def test_erasing_takes_the_revisions_with_it(request, what, chapter, revision):
    chapter.current_revision = revision
    chapter.save()
    request.getfixturevalue(what).delete()
    end_of_transaction()
    assert not ChapterRevision.objects.exists()


def test_a_series_with_books_cannot_be_deleted(book):
    with pytest.raises(ProtectedError):
        book.series.delete()


def test_a_user_with_writing_cannot_be_deleted(wren, revision):
    with pytest.raises(ProtectedError):
        wren.delete()


def test_names_stay_out_of_str(series, book, draft, chapter, revision):
    for thing in (series, book, draft, chapter, revision):
        assert str(thing) == f"{type(thing).__name__} {thing.pk}"


# The live site's limited database user


def test_the_limited_role_can_write_and_is_still_held_to_the_rules(chapter, wren):
    with connection.cursor() as cursor:
        cursor.execute("CREATE ROLE test_app_role NOLOGIN")
        cursor.execute("GRANT USAGE ON SCHEMA public TO test_app_role")
        cursor.execute(
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO test_app_role"
        )
        cursor.execute("SET ROLE test_app_role")
    revision = ChapterRevision.objects.create(
        chapter=chapter, number=1, markdown="Still lit.", created_by=wren
    )
    with refused("revision_never_edited"), transaction.atomic():
        ChapterRevision.objects.filter(pk=revision.pk).update(markdown="Dark.")
    end_of_transaction()
    sql("RESET ROLE")
