"""Database rules and every cell of the access table (task 2.3).

All names, titles and chapter text are invented.
"""

from contextlib import contextmanager

import pytest
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.utils import timezone

from access.models import Grant, GrantRole
from access.policy import Action, Role, can, can_read_chapter, role_for
from accounts.models import User
from library.models import Chapter, ChapterStatus, Draft, Manuscript, Series

pytestmark = pytest.mark.django_db


@contextmanager
def refused(rule):
    with pytest.raises(IntegrityError, match=rule), transaction.atomic():
        yield


@pytest.fixture
def owner():
    return User.objects.create_user("owner_user", is_author=True)


@pytest.fixture
def other_author():
    return User.objects.create_user("other_author", is_author=True)


@pytest.fixture
def reader():
    return User.objects.create_user("reader_user")


@pytest.fixture
def admin():
    return User.objects.create_user("admin_user", is_staff=True)


@pytest.fixture
def world(owner, other_author):
    series = Series.objects.create(owner=owner, name="Nightfall")
    book = Manuscript.objects.create(
        series=series, owner=owner, title="The Paper Lantern", pen_name="W. Reed"
    )
    sibling_book = Manuscript.objects.create(
        series=series, owner=owner, title="Second Lantern", pen_name="W. Reed"
    )
    draft = Draft.objects.create(
        manuscript=book,
        name="Beta Draft",
        is_public=False,
        comments_enabled=True,
        downloads_enabled=False,
    )
    ch_published = Chapter.objects.create(
        draft=draft, title="Arrival", position=1, status=ChapterStatus.PUBLISHED
    )
    ch_upcoming = Chapter.objects.create(
        draft=draft, title="Fog Line", position=2, status=ChapterStatus.UPCOMING
    )
    ch_hidden = Chapter.objects.create(
        draft=draft, title="Spare Key", position=3, status=ChapterStatus.HIDDEN
    )
    standalone_a = Manuscript.objects.create(
        series=None, owner=owner, title="Glass Boat", pen_name="W. Reed"
    )
    standalone_b = Manuscript.objects.create(
        series=None, owner=owner, title="Salt Tower", pen_name="W. Reed"
    )
    other_standalone = Manuscript.objects.create(
        series=None, owner=other_author, title="Winter Pier", pen_name="M. Shore"
    )
    named_standalone_series = Series.objects.create(owner=owner, name="Standalone")
    in_named_standalone = Manuscript.objects.create(
        series=named_standalone_series,
        owner=owner,
        title="Not Standalone",
        pen_name="W. Reed",
    )
    return {
        "series": series,
        "book": book,
        "sibling_book": sibling_book,
        "draft": draft,
        "ch_published": ch_published,
        "ch_upcoming": ch_upcoming,
        "ch_hidden": ch_hidden,
        "standalone_a": standalone_a,
        "standalone_b": standalone_b,
        "other_standalone": other_standalone,
        "named_standalone_series": named_standalone_series,
        "in_named_standalone": in_named_standalone,
    }


def grant_at(user, granted_by, role, level, world):
    target_key = {"series": "series", "manuscript": "book", "draft": "draft"}[level]
    return Grant.objects.create(
        user=user,
        granted_by=granted_by,
        role=role,
        **{level: world[target_key]},
    )


# --- Grant database constraints ---


def test_grant_must_have_exactly_one_target(owner, reader, world):
    with refused("grant_has_exactly_one_target"):
        Grant.objects.create(user=reader, granted_by=owner, role=GrantRole.READER)

    with refused("grant_has_exactly_one_target"):
        Grant.objects.create(
            user=reader,
            granted_by=owner,
            role=GrantRole.READER,
            series=world["series"],
            manuscript=world["book"],
        )

    with refused("grant_has_exactly_one_target"):
        Grant.objects.create(
            user=reader,
            granted_by=owner,
            role=GrantRole.READER,
            manuscript=world["book"],
            draft=world["draft"],
        )

    with refused("grant_has_exactly_one_target"):
        Grant.objects.create(
            user=reader,
            granted_by=owner,
            role=GrantRole.READER,
            series=world["series"],
            manuscript=world["book"],
            draft=world["draft"],
        )


def test_grant_role_rules(owner, reader, world):
    with refused("grant_role_is_known"):
        Grant.objects.create(user=reader, granted_by=owner, role="owner", series=world["series"])

    with refused("grant_on_draft_is_reader_only"):
        Grant.objects.create(
            user=reader, granted_by=owner, role=GrantRole.AUTHOR, draft=world["draft"]
        )

    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.AUTHOR, series=world["series"]
    )
    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.AUTHOR, manuscript=world["book"]
    )
    Grant.objects.create(user=reader, granted_by=owner, role=GrantRole.READER, draft=world["draft"])


@pytest.mark.parametrize("level", ["series", "manuscript", "draft"])
def test_only_one_active_grant_per_user_per_target(owner, reader, world, level):
    first = grant_at(reader, owner, GrantRole.READER, level, world)
    with refused(f"grant_unique_active_user_{level}"):
        grant_at(reader, owner, GrantRole.READER, level, world)

    # Once revoked, a fresh grant on the same target is allowed.
    first.revoked_at = timezone.now()
    first.save(update_fields=["revoked_at"])
    second = grant_at(reader, owner, GrantRole.READER, level, world)
    assert second.is_active
    assert not first.is_active


def test_grant_str_hides_names(owner, reader, world):
    grant = grant_at(reader, owner, GrantRole.READER, "series", world)
    text = str(grant)
    assert reader.username not in text
    assert world["series"].name not in text


# --- Full access table across all three grant levels ---


# Every row of "Reference: access rules" for (none, reader, author, owner, admin).
# Admins cannot open private content or access history until task 5.1 adds logged reasons.
ACCESS_TABLE = {
    Action.READ_PUBLISHED_CHAPTER: {
        "none": False,
        "reader": True,
        "author": True,
        "owner": True,
        "admin": False,
    },
    Action.SEE_UPCOMING_CHAPTER_TITLE: {
        "none": False,
        "reader": True,
        "author": True,
        "owner": True,
        "admin": True,
    },
    Action.READ_HIDDEN_OR_UPCOMING_CHAPTER: {
        "none": False,
        "reader": False,
        "author": True,
        "owner": True,
        "admin": False,
    },
    Action.COMMENT: {
        "none": False,
        "reader": True,
        "author": True,
        "owner": True,
        "admin": False,
    },
    Action.DOWNLOAD_MARKED_COPY: {
        "none": False,
        "reader": True,  # only when draft.downloads_enabled is True
        "author": False,
        "owner": False,
        "admin": False,
    },
    Action.EXPORT_UNMARKED_COPY: {
        "none": False,
        "reader": False,
        "author": True,
        "owner": True,
        "admin": False,
    },
    Action.READ_FEEDBACK: {
        "none": False,
        "reader": False,
        "author": True,
        "owner": True,
        "admin": False,
    },
    Action.EDIT_CHAPTERS: {
        "none": False,
        "reader": False,
        "author": True,
        "owner": True,
        "admin": False,
    },
    Action.MANAGE_CHAPTER_LIFECYCLE: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": True,
        "admin": False,
    },
    Action.CHANGE_DRAFT_SETTINGS: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": True,
        "admin": False,
    },
    Action.MANAGE_READERS: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": True,
        "admin": False,
    },
    Action.VIEW_ACCESS_HISTORY: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": True,
        "admin": False,
    },
    Action.MANAGE_STRUCTURE: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": True,
        "admin": False,
    },
    Action.SUSPEND_USER: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": False,
        "admin": True,
    },
    Action.FORCE_HIDE_DRAFT: {
        "none": False,
        "reader": False,
        "author": False,
        "owner": False,
        "admin": True,
    },
}


@pytest.mark.parametrize("level", ["series", "manuscript", "draft"])
def test_every_cell_of_the_access_table_at_every_grant_level(owner, reader, admin, world, level):
    draft = world["draft"]
    ch_pub = world["ch_published"]
    ch_up = world["ch_upcoming"]
    ch_hid = world["ch_hidden"]

    coauthor = User.objects.create_user("coauthor_user")
    stranger = User.objects.create_user("stranger_user")

    grant_at(reader, owner, GrantRole.READER, level, world)
    if level != "draft":  # Draft grants are reader-only (checked separately by DB constraint).
        grant_at(coauthor, owner, GrantRole.AUTHOR, level, world)

    actors = {
        "none": stranger,
        "reader": reader,
        "owner": owner,
        "admin": admin,
    }
    if level != "draft":
        actors["author"] = coauthor

    targets = {
        Action.READ_PUBLISHED_CHAPTER: ch_pub,
        Action.SEE_UPCOMING_CHAPTER_TITLE: ch_up,
        Action.READ_HIDDEN_OR_UPCOMING_CHAPTER: ch_hid,
        Action.COMMENT: draft,
        Action.DOWNLOAD_MARKED_COPY: draft,
        Action.EXPORT_UNMARKED_COPY: draft,
        Action.READ_FEEDBACK: draft,
        Action.EDIT_CHAPTERS: draft,
        Action.MANAGE_CHAPTER_LIFECYCLE: draft,
        Action.CHANGE_DRAFT_SETTINGS: draft,
        Action.MANAGE_READERS: draft,
        Action.VIEW_ACCESS_HISTORY: draft,
        Action.MANAGE_STRUCTURE: draft,
        Action.SUSPEND_USER: stranger,
        Action.FORCE_HIDE_DRAFT: draft,
    }

    # With downloads enabled, readers (and only readers) may download a marked copy.
    draft.downloads_enabled = True
    draft.save(update_fields=["downloads_enabled"])

    for action, expected_by_role in ACCESS_TABLE.items():
        for label, actor in actors.items():
            assert can(actor, action, targets[action]) is expected_by_role[label], (
                f"level={level} action={action} role={label}"
            )

    # Upcoming chapters are readable only by co-author and owner, never reader/admin/stranger.
    for label, actor in actors.items():
        assert can(actor, Action.READ_HIDDEN_OR_UPCOMING_CHAPTER, ch_up) is (
            label in {"author", "owner"}
        )
        assert can_read_chapter(actor, ch_pub) is (label in {"reader", "author", "owner"})
        assert can_read_chapter(actor, ch_up) is (label in {"author", "owner"})
        assert can_read_chapter(actor, ch_hid) is (label in {"author", "owner"})

    # Readers cannot comment on hidden or upcoming chapters they can't read.
    assert not can(reader, Action.COMMENT, ch_up)
    assert not can(reader, Action.COMMENT, ch_hid)
    assert can(reader, Action.COMMENT, ch_pub)

    # Turning downloads off blocks marked downloads even for readers.
    draft.downloads_enabled = False
    draft.save(update_fields=["downloads_enabled"])
    assert not can(reader, Action.DOWNLOAD_MARKED_COPY, draft)

    # Turning comments off blocks commenting for everyone, including the owner.
    draft.comments_enabled = False
    draft.save(update_fields=["comments_enabled"])
    for actor in actors.values():
        assert not can(actor, Action.COMMENT, draft)


# --- Role precedence, revocation, public drafts ---


def test_highest_role_wins_and_revocation_is_immediate(owner, reader, world):
    s_grant = Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, series=world["series"]
    )
    b_grant = Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.AUTHOR, manuscript=world["book"]
    )
    assert role_for(reader, world["series"]) is Role.READER
    assert role_for(reader, world["book"]) is Role.AUTHOR
    assert role_for(reader, world["draft"]) is Role.AUTHOR
    assert role_for(reader, world["sibling_book"]) is Role.READER

    # Lower draft grant does not downgrade a co-author.
    Grant.objects.create(user=reader, granted_by=owner, role=GrantRole.READER, draft=world["draft"])
    assert role_for(reader, world["draft"]) is Role.AUTHOR

    # Revoking book grant drops reader back to series-level reader immediately.
    b_grant.revoked_at = timezone.now()
    b_grant.save(update_fields=["revoked_at"])
    assert role_for(reader, world["draft"]) is Role.READER

    # Revoking series grant leaves only draft-level reader on draft, none on sibling book.
    s_grant.revoked_at = timezone.now()
    s_grant.save(update_fields=["revoked_at"])
    assert role_for(reader, world["draft"]) is Role.READER
    assert role_for(reader, world["sibling_book"]) is None


def test_public_draft_grants_reader_to_signed_in_users_only(owner, reader, world):
    draft = world["draft"]
    draft.is_public = True
    draft.downloads_enabled = True
    draft.save(update_fields=["is_public", "downloads_enabled"])

    assert role_for(reader, draft) is Role.READER
    assert can_read_chapter(reader, world["ch_published"])
    assert not can_read_chapter(reader, world["ch_upcoming"])
    assert role_for(reader, world["sibling_book"]) is None

    # Owner is not downgraded by is_public.
    assert role_for(owner, draft) is Role.OWNER
    assert not can(owner, Action.DOWNLOAD_MARKED_COPY, draft)
    assert can(owner, Action.EXPORT_UNMARKED_COPY, draft)

    # Signed-out visitors get nothing even on a public draft.
    assert role_for(AnonymousUser(), draft) is None
    assert not can_read_chapter(AnonymousUser(), world["ch_published"])
    assert role_for(None, draft) is None


# --- D7: standalone isolation and series literally named "Standalone" ---


def test_standalone_grant_never_leaks_to_other_standalone_books(owner, reader, world):
    a_draft = Draft.objects.create(manuscript=world["standalone_a"], name="Draft")
    b_draft = Draft.objects.create(manuscript=world["standalone_b"], name="Draft")
    other_draft = Draft.objects.create(manuscript=world["other_standalone"], name="Draft")

    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, manuscript=world["standalone_a"]
    )
    assert role_for(reader, world["standalone_a"]) is Role.READER
    assert role_for(reader, a_draft) is Role.READER
    assert role_for(reader, world["standalone_b"]) is None
    assert role_for(reader, b_draft) is None
    assert role_for(reader, world["other_standalone"]) is None
    assert role_for(reader, other_draft) is None

    assert set(Manuscript.objects.visible_to(reader)) == {world["standalone_a"]}
    assert set(Draft.objects.visible_to(reader)) == {a_draft}


def test_grant_on_series_named_standalone_does_not_touch_real_standalones(owner, reader, world):
    Grant.objects.create(
        user=reader,
        granted_by=owner,
        role=GrantRole.READER,
        series=world["named_standalone_series"],
    )
    assert role_for(reader, world["in_named_standalone"]) is Role.READER
    assert role_for(reader, world["standalone_a"]) is None
    assert role_for(reader, world["standalone_b"]) is None
    assert role_for(reader, world["other_standalone"]) is None


def test_moving_book_to_standalone_removes_series_access(owner, reader, world):
    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, series=world["series"]
    )
    assert role_for(reader, world["book"]) is Role.READER

    book = world["book"]
    book.series = None
    book.save(update_fields=["series"])
    assert role_for(reader, book) is None
    assert role_for(reader, world["draft"]) is None
    assert role_for(reader, world["sibling_book"]) is Role.READER


# --- Overrides: suspended, force-hidden, deleted, admin owning own book ---


def test_suspended_user_loses_all_access(owner, admin, world):
    owner.suspended_at = timezone.now()
    owner.save(update_fields=["suspended_at"])
    admin.suspended_at = timezone.now()
    admin.save(update_fields=["suspended_at"])

    assert role_for(owner, world["series"]) is None
    assert role_for(owner, world["book"]) is None
    assert role_for(owner, world["draft"]) is None
    assert not can_read_chapter(owner, world["ch_published"])
    assert not can(admin, Action.SUSPEND_USER, owner)
    assert not can(admin, Action.FORCE_HIDE_DRAFT, world["draft"])
    assert not can(admin, Action.SEE_UPCOMING_CHAPTER_TITLE, world["ch_upcoming"])
    assert Manuscript.objects.visible_to(owner).count() == 0
    assert Chapter.objects.visible_to(owner).count() == 0
    assert Chapter.objects.listed_for(admin).count() == 0


def test_force_hidden_draft_is_open_only_to_owner(owner, reader, admin, world):
    coauthor = User.objects.create_user("coauthor_fh")
    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, manuscript=world["book"]
    )
    Grant.objects.create(
        user=coauthor, granted_by=owner, role=GrantRole.AUTHOR, manuscript=world["book"]
    )

    draft = world["draft"]
    draft.is_public = True
    draft.force_hidden_at = timezone.now()
    draft.save(update_fields=["is_public", "force_hidden_at"])

    # Non-owners (including co-author and admin without a reason) cannot open it.
    for actor in (reader, coauthor, admin):
        assert role_for(actor, draft) is None
        assert not can_read_chapter(actor, world["ch_published"])
        assert not can(actor, Action.SEE_UPCOMING_CHAPTER_TITLE, world["ch_upcoming"])
        assert draft not in Draft.objects.visible_to(actor)
        assert world["ch_published"] not in Chapter.objects.visible_to(actor)
        assert world["ch_upcoming"] not in Chapter.objects.listed_for(actor)

    # Admin can still manage the force-hide state itself.
    assert can(admin, Action.FORCE_HIDE_DRAFT, draft)

    # Owner can still open their own force-hidden draft.
    assert role_for(owner, draft) is Role.OWNER
    assert can_read_chapter(owner, world["ch_hidden"])
    assert draft in Draft.objects.visible_to(owner)


def test_deleted_manuscript_blocks_everyone_except_owner_restore(owner, reader, admin, world):
    coauthor = User.objects.create_user("coauthor_del")
    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, manuscript=world["book"]
    )
    Grant.objects.create(
        user=coauthor, granted_by=owner, role=GrantRole.AUTHOR, manuscript=world["book"]
    )

    book = world["book"]
    book.deleted_at = timezone.now()
    book.save(update_fields=["deleted_at"])

    for actor in (owner, reader, coauthor, admin):
        assert role_for(actor, book) is None
        assert role_for(actor, world["draft"]) is None
        assert not can_read_chapter(actor, world["ch_published"])
        assert not can(actor, Action.SEE_UPCOMING_CHAPTER_TITLE, world["ch_upcoming"])
        assert book not in Manuscript.objects.visible_to(actor)
        assert world["draft"] not in Draft.objects.visible_to(actor)
        assert world["ch_published"] not in Chapter.objects.visible_to(actor)
        assert world["ch_upcoming"] not in Chapter.objects.listed_for(actor)

    assert can(owner, Action.RESTORE_MANUSCRIPT, book)
    assert not can(reader, Action.RESTORE_MANUSCRIPT, book)
    assert not can(coauthor, Action.RESTORE_MANUSCRIPT, book)
    assert not can(admin, Action.RESTORE_MANUSCRIPT, book)
    assert not can(admin, Action.FORCE_HIDE_DRAFT, world["draft"])


def test_admin_who_owns_book_gets_owner_rights_on_it(owner, world):
    owner.is_staff = True
    owner.save(update_fields=["is_staff"])

    assert role_for(owner, world["draft"]) is Role.OWNER
    assert can_read_chapter(owner, world["ch_hidden"])
    assert can(owner, Action.MANAGE_READERS, world["draft"])
    assert can(owner, Action.FORCE_HIDE_DRAFT, world["draft"])
    assert can(owner, Action.SUSPEND_USER, owner)


# --- Querysets: visible_to and listed_for ---


def test_querysets_match_access_rules_without_duplicates(owner, reader, admin, world):
    coauthor = User.objects.create_user("coauthor_qs")
    # Overlapping grants must not duplicate rows.
    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, series=world["series"]
    )
    Grant.objects.create(
        user=reader, granted_by=owner, role=GrantRole.READER, manuscript=world["book"]
    )
    Grant.objects.create(user=reader, granted_by=owner, role=GrantRole.READER, draft=world["draft"])
    Grant.objects.create(
        user=coauthor, granted_by=owner, role=GrantRole.AUTHOR, manuscript=world["book"]
    )

    assert list(Series.objects.visible_to(reader)) == [world["series"]]
    assert Manuscript.objects.visible_to(reader).count() == 2
    assert set(Manuscript.objects.visible_to(reader)) == {world["book"], world["sibling_book"]}
    assert list(Draft.objects.visible_to(reader)) == [world["draft"]]

    # Reader can read only published text, and see published + upcoming titles.
    assert list(Chapter.objects.visible_to(reader)) == [world["ch_published"]]
    assert set(Chapter.objects.listed_for(reader)) == {
        world["ch_published"],
        world["ch_upcoming"],
    }

    # Co-author can read and list all chapters of the granted book.
    assert set(Chapter.objects.visible_to(coauthor)) == {
        world["ch_published"],
        world["ch_upcoming"],
        world["ch_hidden"],
    }
    assert set(Chapter.objects.listed_for(coauthor)) == {
        world["ch_published"],
        world["ch_upcoming"],
        world["ch_hidden"],
    }

    # Admin sees zero private chapter text, and only upcoming titles.
    assert Chapter.objects.visible_to(admin).count() == 0
    assert list(Chapter.objects.listed_for(admin)) == [world["ch_upcoming"]]

    # Anonymous sees nothing.
    for qs in (
        Series.objects.visible_to(AnonymousUser()),
        Manuscript.objects.visible_to(AnonymousUser()),
        Draft.objects.visible_to(AnonymousUser()),
        Chapter.objects.visible_to(AnonymousUser()),
        Chapter.objects.listed_for(AnonymousUser()),
    ):
        assert qs.count() == 0
