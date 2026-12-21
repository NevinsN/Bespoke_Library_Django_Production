"""What authors write: series > manuscripts > drafts > chapters > revisions.

A manuscript's series is optional, and one without a series is standalone. Only
that link decides it: series names are just text, and no name is special.

The database enforces the rules here, so they hold even for code that skips
validation. Three rules can't be written as Django constraints, so they are SQL
in migrations/0002_database_rules.py (keep them if migrations are ever squashed):

- a manuscript has the same owner as its series, if it has one
- a chapter's current revision is one of its own
- a revision can't be changed
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models.functions import Length, Lower
from django.db.models.lookups import LessThanOrEqual
from django.utils import timezone

# In characters. Several times the length of a very long chapter.
MAX_MARKDOWN_LENGTH = 1_000_000


def count_words(markdown):
    """Count words, leaving out markdown symbols standing alone, such as # and ***."""
    return sum(any(char.isalnum() for char in part) for part in markdown.split())


class ChapterStatus(models.TextChoices):
    HIDDEN = "hidden"
    UPCOMING = "upcoming"
    PUBLISHED = "published"


class LibraryModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        abstract = True

    def __str__(self):
        # Leaves out names and titles, so they can't end up in logs.
        return f"{type(self).__name__} {self.pk}"


class SeriesQuerySet(models.QuerySet):
    def visible_to(self, user):
        from access import policy

        return policy.visible_series(user, self)


class ManuscriptQuerySet(models.QuerySet):
    def visible_to(self, user):
        from access import policy

        return policy.visible_manuscripts(user, self)


class DraftQuerySet(models.QuerySet):
    def visible_to(self, user):
        from access import policy

        return policy.visible_drafts(user, self)


class ChapterQuerySet(models.QuerySet):
    def visible_to(self, user):
        from access import policy

        return policy.visible_chapters(user, self)

    def listed_for(self, user):
        from access import policy

        return policy.listed_chapters(user, self)


class Series(LibraryModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="series"
    )
    name = models.CharField(max_length=128)

    objects = SeriesQuerySet.as_manager()

    class Meta:
        verbose_name_plural = "series"
        constraints = [
            # Per author, so two authors can use the same name.
            models.UniqueConstraint(
                "owner",
                Lower("name"),
                name="series_name_unique_per_owner",
                violation_error_message="You already have a series with that name.",
            ),
            # Otherwise a name with a space on the end would slip past the rules here.
            models.CheckConstraint(
                condition=models.Q(name__regex=r"^\S") & models.Q(name__regex=r"\S$"),
                name="series_name_has_no_outer_spaces",
                violation_error_message="A series name can't be blank, or start or end with space.",
            ),
            # Lets the database check that a manuscript's owner is its series' owner.
            models.UniqueConstraint(fields=["id", "owner"], name="series_id_and_owner"),
        ]


class Manuscript(LibraryModel):
    # Empty means standalone (roadmap D7). To find a book's series, start from the book:
    # Series.objects.filter(manuscripts=book). Never filter(series=book.series): when
    # that's empty, it matches every standalone book, by every author.
    series = models.ForeignKey(
        Series, on_delete=models.PROTECT, null=True, blank=True, related_name="manuscripts"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="manuscripts"
    )
    title = models.CharField(max_length=200)
    pen_name = models.CharField(max_length=100)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = ManuscriptQuerySet.as_manager()

    @property
    def is_standalone(self):
        """Whether it has no series. Not stored, so it can't disagree with series."""
        return self.series_id is None


class Draft(LibraryModel):
    manuscript = models.ForeignKey(Manuscript, on_delete=models.CASCADE, related_name="drafts")
    name = models.CharField(max_length=100)
    # default is for Python, and db_default for inserts that don't go through the model.
    # Both are needed: with db_default alone, an unsaved draft's is_public counts as true.
    is_public = models.BooleanField(default=False, db_default=False)
    comments_enabled = models.BooleanField(default=True, db_default=True)
    downloads_enabled = models.BooleanField(default=False, db_default=False)
    visible_mark = models.BooleanField(default=True, db_default=True)
    force_hidden_at = models.DateTimeField(null=True, blank=True)

    objects = DraftQuerySet.as_manager()


class Chapter(LibraryModel):
    draft = models.ForeignKey(Draft, on_delete=models.CASCADE, related_name="chapters")
    title = models.CharField(max_length=200)
    position = models.PositiveIntegerField()
    status = models.CharField(
        max_length=9,
        choices=ChapterStatus,
        default=ChapterStatus.HIDDEN,
        db_default=ChapterStatus.HIDDEN,
    )
    # RESTRICT: the current revision can't be deleted alone, only with its chapter.
    current_revision = models.ForeignKey(
        "ChapterRevision", on_delete=models.RESTRICT, null=True, blank=True, related_name="+"
    )

    objects = ChapterQuerySet.as_manager()

    class Meta:
        constraints = [
            # Checked at the end of the transaction, so two chapters can swap places.
            models.UniqueConstraint(
                fields=["draft", "position"],
                name="chapter_position_unique_per_draft",
                deferrable=models.Deferrable.DEFERRED,
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ChapterStatus.values),
                name="chapter_status_is_known",
            ),
        ]


class ChapterRevision(LibraryModel):
    """The exact text of a chapter at one time. To change it, add another."""

    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="revisions")
    number = models.PositiveIntegerField()
    markdown = models.TextField()
    word_count = models.PositiveIntegerField(editable=False)
    # Can't be SET_NULL, which would edit the revision. Task 6.2 decides account deletion.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="chapter_revisions"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["chapter", "number"], name="revision_number_unique_per_chapter"
            ),
            models.CheckConstraint(
                condition=models.Q(number__gte=1), name="revision_number_starts_at_1"
            ),
            models.CheckConstraint(
                condition=LessThanOrEqual(Length("markdown"), MAX_MARKDOWN_LENGTH),
                name="revision_markdown_not_too_long",
                violation_error_message="That chapter is too long.",
            ),
            # Lets the database check that a current revision belongs to its chapter.
            models.UniqueConstraint(fields=["id", "chapter"], name="revision_id_and_chapter"),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding:
            self.word_count = count_words(self.markdown)
        super().save(*args, **kwargs)
