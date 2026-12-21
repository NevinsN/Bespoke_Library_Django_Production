"""The single place that decides who may see or do what.

Follows "Reference: access rules" in docs/LAUNCH_ROADMAP.md. Every page, API
and download should check access here, and fetch content through the
``visible_to`` (and ``listed_for``) queryset methods that delegate here.

Rules that matter most:
- Suspended users and signed-out visitors get nothing.
- Deleted books are closed to everyone except the owner's restore action.
- Force-hidden drafts are open only to their owner (admins need a reason in 5.1).
- Standalone books have ``series=None`` and get nothing from the series level.
  Series grants are always looked up from the book (``series__manuscripts=book``)
  or guarded with ``series__isnull=False``, never ``filter(series=book.series)``.
- Admins cannot open other people's private work until task 5.1 adds logged reasons.
"""

from enum import StrEnum

from django.db.models import Exists, OuterRef, Q

from library.models import Chapter, ChapterStatus, Draft, Manuscript, Series

from .models import Grant, GrantRole


class Role(StrEnum):
    READER = "reader"
    AUTHOR = "author"
    OWNER = "owner"


ROLE_RANK = {
    Role.READER: 1,
    Role.AUTHOR: 2,
    Role.OWNER: 3,
}


class Action(StrEnum):
    READ_PUBLISHED_CHAPTER = "read_published_chapter"
    SEE_UPCOMING_CHAPTER_TITLE = "see_upcoming_chapter_title"
    READ_HIDDEN_OR_UPCOMING_CHAPTER = "read_hidden_or_upcoming_chapter"
    COMMENT = "comment"
    DOWNLOAD_MARKED_COPY = "download_marked_copy"
    EXPORT_UNMARKED_COPY = "export_unmarked_copy"
    READ_FEEDBACK = "read_feedback"
    EDIT_CHAPTERS = "edit_chapters"
    MANAGE_CHAPTER_LIFECYCLE = "manage_chapter_lifecycle"
    CHANGE_DRAFT_SETTINGS = "change_draft_settings"
    MANAGE_READERS = "manage_readers"
    VIEW_ACCESS_HISTORY = "view_access_history"
    MANAGE_STRUCTURE = "manage_structure"
    SUSPEND_USER = "suspend_user"
    FORCE_HIDE_DRAFT = "force_hide_draft"
    RESTORE_MANUSCRIPT = "restore_manuscript"


_READER_OR_ABOVE = frozenset({Role.READER, Role.AUTHOR, Role.OWNER})
_AUTHOR_OR_ABOVE = frozenset({Role.AUTHOR, Role.OWNER})


def _is_active_user(user):
    return user is not None and user.is_authenticated and not user.is_suspended


def _is_active_admin(user):
    return _is_active_user(user) and bool(user.is_staff)


def _best_role(roles):
    return max(roles, key=ROLE_RANK.__getitem__, default=None)


def _grant_roles(grants):
    return {Role(role) for role in grants.values_list("role", flat=True)}


def role_for(user, target):
    """Return the user's highest effective Role on a Series, Manuscript or Draft, or None."""
    if not _is_active_user(user):
        return None

    if isinstance(target, Series):
        if target.owner_id == user.id:
            return Role.OWNER
        grants = Grant.objects.filter(user=user, revoked_at__isnull=True, series=target)
        return _best_role(_grant_roles(grants))

    if isinstance(target, Manuscript):
        if target.deleted_at is not None:
            return None
        if target.owner_id == user.id:
            return Role.OWNER
        # Start from the book so a standalone manuscript (series=None) matches zero series grants.
        grants = Grant.objects.filter(user=user, revoked_at__isnull=True).filter(
            Q(manuscript=target) | Q(series__manuscripts=target)
        )
        return _best_role(_grant_roles(grants))

    if isinstance(target, Draft):
        manuscript = target.manuscript
        if manuscript.deleted_at is not None:
            return None
        if manuscript.owner_id == user.id:
            return Role.OWNER
        if target.force_hidden_at is not None:
            return None
        # Start from the book so a standalone manuscript (series=None) matches zero series grants.
        grants = Grant.objects.filter(user=user, revoked_at__isnull=True).filter(
            Q(draft=target) | Q(manuscript=manuscript) | Q(series__manuscripts=manuscript)
        )
        roles = _grant_roles(grants)
        if target.is_public:
            roles.add(Role.READER)
        return _best_role(roles)

    raise TypeError(f"Unsupported target type: {type(target).__name__}")


def _draft_of(target):
    if isinstance(target, Chapter):
        return target.draft
    if isinstance(target, Draft):
        return target
    return None


def _is_available_for_admin_title_view(draft):
    return draft.manuscript.deleted_at is None and draft.force_hidden_at is None


def can(user, action, target=None):
    """Return True if ``user`` may perform ``action`` on ``target``."""
    if not _is_active_user(user):
        return False

    if action is Action.SUSPEND_USER:
        return _is_active_admin(user)

    if action is Action.FORCE_HIDE_DRAFT:
        return (
            isinstance(target, Draft)
            and target.manuscript.deleted_at is None
            and _is_active_admin(user)
        )

    if action is Action.RESTORE_MANUSCRIPT:
        return (
            isinstance(target, Manuscript)
            and target.deleted_at is not None
            and target.owner_id == user.id
        )

    if action in (Action.MANAGE_READERS, Action.MANAGE_STRUCTURE):
        return isinstance(target, (Series, Manuscript, Draft)) and role_for(user, target) is (
            Role.OWNER
        )

    draft = _draft_of(target)
    if draft is None:
        return False

    role = role_for(user, draft)

    if action is Action.READ_PUBLISHED_CHAPTER:
        if isinstance(target, Chapter) and target.status != ChapterStatus.PUBLISHED:
            return False
        return role in _READER_OR_ABOVE

    if action is Action.SEE_UPCOMING_CHAPTER_TITLE:
        if isinstance(target, Chapter) and target.status != ChapterStatus.UPCOMING:
            return False
        if role in _READER_OR_ABOVE:
            return True
        return _is_available_for_admin_title_view(draft) and _is_active_admin(user)

    if action is Action.READ_HIDDEN_OR_UPCOMING_CHAPTER:
        if isinstance(target, Chapter) and target.status not in (
            ChapterStatus.HIDDEN,
            ChapterStatus.UPCOMING,
        ):
            return False
        return role in _AUTHOR_OR_ABOVE

    if action is Action.COMMENT:
        if not draft.comments_enabled:
            return False
        if isinstance(target, Chapter):
            return can_read_chapter(user, target)
        return role in _READER_OR_ABOVE

    if action is Action.DOWNLOAD_MARKED_COPY:
        return isinstance(target, Draft) and role is Role.READER and draft.downloads_enabled

    if action in (Action.EXPORT_UNMARKED_COPY, Action.READ_FEEDBACK):
        return isinstance(target, Draft) and role in _AUTHOR_OR_ABOVE

    if action is Action.EDIT_CHAPTERS:
        return role in _AUTHOR_OR_ABOVE

    if action is Action.MANAGE_CHAPTER_LIFECYCLE:
        return role is Role.OWNER

    if action in (Action.CHANGE_DRAFT_SETTINGS, Action.VIEW_ACCESS_HISTORY):
        return isinstance(target, Draft) and role is Role.OWNER

    raise ValueError(f"Unknown action: {action!r}")


def can_read_chapter(user, chapter):
    """Return True if ``user`` may read ``chapter``'s text."""
    if chapter.status == ChapterStatus.PUBLISHED:
        return can(user, Action.READ_PUBLISHED_CHAPTER, chapter)
    return can(user, Action.READ_HIDDEN_OR_UPCOMING_CHAPTER, chapter)


def visible_series(user, queryset=None):
    """Series owned by, granted to, or holding a visible book for ``user``."""
    qs = Series.objects.all() if queryset is None else queryset
    if not _is_active_user(user):
        return qs.none()

    direct_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, series_id=OuterRef("pk")
    )
    visible_book = Manuscript.objects.visible_to(user).filter(series_id=OuterRef("pk"))
    return qs.filter(Q(owner=user) | Exists(direct_grant) | Exists(visible_book))


def visible_manuscripts(user, queryset=None):
    """Non-deleted manuscripts ``user`` owns, has access to, or has a visible draft in."""
    qs = Manuscript.objects.all() if queryset is None else queryset
    if not _is_active_user(user):
        return qs.none()

    book_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, manuscript_id=OuterRef("pk")
    )
    series_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, series_id=OuterRef("series_id")
    )
    visible_draft = Draft.objects.visible_to(user).filter(manuscript_id=OuterRef("pk"))
    return qs.filter(deleted_at__isnull=True).filter(
        Q(owner=user)
        | Exists(book_grant)
        | (Q(series__isnull=False) & Exists(series_grant))
        | Exists(visible_draft)
    )


def visible_drafts(user, queryset=None):
    """Drafts ``user`` may open (force-hidden drafts only for their owner)."""
    qs = Draft.objects.all() if queryset is None else queryset
    if not _is_active_user(user):
        return qs.none()

    draft_grant = Grant.objects.filter(user=user, revoked_at__isnull=True, draft_id=OuterRef("pk"))
    book_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, manuscript_id=OuterRef("manuscript_id")
    )
    series_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, series_id=OuterRef("manuscript__series_id")
    )
    non_owner_access = Q(force_hidden_at__isnull=True) & (
        Q(is_public=True)
        | Exists(draft_grant)
        | Exists(book_grant)
        | (Q(manuscript__series__isnull=False) & Exists(series_grant))
    )
    return qs.filter(manuscript__deleted_at__isnull=True).filter(
        Q(manuscript__owner=user) | non_owner_access
    )


def _chapter_role_filters(user):
    draft_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, draft_id=OuterRef("draft_id")
    )
    book_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, manuscript_id=OuterRef("draft__manuscript_id")
    )
    series_grant = Grant.objects.filter(
        user=user, revoked_at__isnull=True, series_id=OuterRef("draft__manuscript__series_id")
    )
    book_author_grant = book_grant.filter(role=GrantRole.AUTHOR)
    series_author_grant = series_grant.filter(role=GrantRole.AUTHOR)

    is_owner = Q(draft__manuscript__owner=user)
    not_force_hidden = Q(draft__force_hidden_at__isnull=True)
    is_coauthor = not_force_hidden & (
        Exists(book_author_grant)
        | (Q(draft__manuscript__series__isnull=False) & Exists(series_author_grant))
    )
    has_reader_access = not_force_hidden & (
        Q(draft__is_public=True)
        | Exists(draft_grant)
        | Exists(book_grant)
        | (Q(draft__manuscript__series__isnull=False) & Exists(series_grant))
    )
    return is_owner, is_coauthor, has_reader_access, not_force_hidden


def visible_chapters(user, queryset=None):
    """Chapters whose text ``user`` may read. Never includes private text for admins."""
    qs = Chapter.objects.all() if queryset is None else queryset
    if not _is_active_user(user):
        return qs.none()

    is_owner, is_coauthor, has_reader_access, _ = _chapter_role_filters(user)
    return qs.filter(draft__manuscript__deleted_at__isnull=True).filter(
        is_owner | is_coauthor | (has_reader_access & Q(status=ChapterStatus.PUBLISHED))
    )


def listed_chapters(user, queryset=None):
    """Chapters whose titles ``user`` may see (includes upcoming titles for admins)."""
    qs = Chapter.objects.all() if queryset is None else queryset
    if not _is_active_user(user):
        return qs.none()

    is_owner, is_coauthor, has_reader_access, not_force_hidden = _chapter_role_filters(user)
    allowed = (
        is_owner
        | is_coauthor
        | (has_reader_access & Q(status__in=[ChapterStatus.PUBLISHED, ChapterStatus.UPCOMING]))
    )
    if _is_active_admin(user):
        allowed = allowed | (not_force_hidden & Q(status=ChapterStatus.UPCOMING))
    return qs.filter(draft__manuscript__deleted_at__isnull=True).filter(allowed)
