"""Create invented local data covering every content and access case for 2.2 and 2.3.

Refuses to run against a non-local database. Safe to run more than once.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from access.models import Grant, GrantRole
from accounts.models import User
from config.database import LOCAL_HOSTS
from library.models import Chapter, ChapterRevision, ChapterStatus, Draft, Manuscript, Series

USERS = (
    ("seed_admin", {"is_staff": True, "is_author": False}),
    ("seed_author_1", {"is_staff": False, "is_author": True}),
    ("seed_author_2", {"is_staff": False, "is_author": True}),
    ("seed_reader_1", {"is_staff": False, "is_author": False}),
    ("seed_reader_2", {"is_staff": False, "is_author": False}),
    ("seed_reader_3", {"is_staff": False, "is_author": False}),
)


class Command(BaseCommand):
    help = (
        "Create invented local users, series, books, drafts and chapters covering "
        "every content case. Refuses to run against a non-local database."
    )

    def handle(self, *args, **options):
        db_host = settings.DATABASES["default"].get("HOST", "")
        if db_host not in LOCAL_HOSTS:
            raise CommandError(
                "seed_data only runs against a local database. Refusing to seed a non-local host."
            )

        with transaction.atomic():
            users = self._create_users()
            items = self._create_library(users["seed_author_1"], users["seed_author_2"])
            self._create_grants(users, items)

        self.stdout.write(
            f"Seeded local data: "
            f"{User.objects.filter(username__startswith='seed_').count()} seed users, "
            f"{Series.objects.count()} series, "
            f"{Manuscript.objects.count()} manuscripts, "
            f"{Draft.objects.count()} drafts, "
            f"{Chapter.objects.count()} chapters, "
            f"{ChapterRevision.objects.count()} revisions, "
            f"{Grant.objects.count()} grants."
        )

    def _create_users(self):
        created = {}
        for username, roles in USERS:
            user = User.objects.filter(username__iexact=username).first()
            if user is None:
                user = User.objects.create_user(username, **roles)
            created[username] = user
        return created

    def _create_library(self, author_1, author_2):
        # Two authors share the same series name to exercise per-author uniqueness.
        a1_clockwork = self._series(author_1, "Clockwork Tide")
        a2_clockwork = self._series(author_2, "Clockwork Tide")
        # A real series literally named "Standalone" (roadmap D7): no name is special.
        a1_named_standalone = self._series(author_1, "Standalone")

        # Author 1: multi-book series ready for series-level access in task 2.3.
        harbor = self._manuscript(author_1, "Harbor of Brass", "A. Mercer", series=a1_clockwork)
        beta_draft = self._draft(harbor, "Beta Draft 1")
        self._chapter(
            beta_draft,
            author_1,
            position=1,
            title="Low Water",
            status=ChapterStatus.PUBLISHED,
            revisions=[
                "# Low Water\n\nThe harbor bells rang twice before dawn broke over the quay.",
                "# Low Water\n\nThe harbor bells rang twice before dawn broke over the quay. "
                "Below the seawall, the lock gates hummed awake.",
            ],
        )
        self._chapter(
            beta_draft,
            author_1,
            position=2,
            title="The Lantern Keeper",
            status=ChapterStatus.UPCOMING,
            revisions=[
                "# The Lantern Keeper\n\nA thin ribbon of smoke curled from the breakwater tower."
            ],
        )
        self._chapter(
            beta_draft,
            author_1,
            position=3,
            title="Beneath the Lock",
            status=ChapterStatus.HIDDEN,
            revisions=[
                "# Beneath the Lock\n\nNo chart marked the narrow stair behind the third sluice."
            ],
        )
        public_preview = self._draft(
            harbor, "Public Preview", is_public=True, downloads_enabled=True
        )
        self._chapter(
            public_preview,
            author_1,
            position=1,
            title="Opening Tide",
            status=ChapterStatus.PUBLISHED,
            revisions=["# Opening Tide\n\nEvery clock in the district kept time by the sea."],
        )

        salt_engine = self._manuscript(
            author_1, "The Salt Engine", "A. Mercer", series=a1_clockwork
        )
        salt_draft = self._draft(salt_engine, "First Draft")
        self._chapter(
            salt_draft,
            author_1,
            position=1,
            title="Cold Steam",
            status=ChapterStatus.PUBLISHED,
            revisions=["# Cold Steam\n\nBy winter the brass boiler barely thawed the courtyard."],
        )

        # Author 1: standalone book with a force-hidden draft.
        glass_meridian = self._manuscript(author_1, "Glass Meridian", "A. Mercer", series=None)
        force_hidden = self._draft(glass_meridian, "Force-Hidden Draft", force_hidden=True)
        self._chapter(
            force_hidden,
            author_1,
            position=1,
            title="Redacted Signal",
            status=ChapterStatus.PUBLISHED,
            revisions=["# Redacted Signal\n\nThe message arrived with every second line missing."],
        )

        # Author 1: standalone book (series is None) covering all chapter states.
        lighthouse = self._manuscript(author_1, "Paper Lighthouse", "A. Mercer", series=None)
        reader_draft = self._draft(lighthouse, "Reader Draft")
        self._chapter(
            reader_draft,
            author_1,
            position=1,
            title="First Beam",
            status=ChapterStatus.PUBLISHED,
            revisions=["# First Beam\n\nFolded charts lined the stairs from floor to lantern."],
        )
        self._chapter(
            reader_draft,
            author_1,
            position=2,
            title="Fog Line",
            status=ChapterStatus.UPCOMING,
            revisions=["# Fog Line\n\nThe coast vanished ten paces beyond the porch rail."],
        )
        self._chapter(
            reader_draft,
            author_1,
            position=3,
            title="Spare Lens",
            status=ChapterStatus.HIDDEN,
            revisions=["# Spare Lens\n\nWrapped in sailcloth, the spare glass weighed more."],
        )

        # Author 1: book inside a series literally named "Standalone".
        not_standalone = self._manuscript(
            author_1, "Not Actually Standalone", "A. Mercer", series=a1_named_standalone
        )
        named_series_draft = self._draft(not_standalone, "Series Draft")
        self._chapter(
            named_series_draft,
            author_1,
            position=1,
            title="False Label",
            status=ChapterStatus.PUBLISHED,
            revisions=["# False Label\n\nThe crate said empty, yet it rattled when lifted."],
        )

        # Author 2: same series name as Author 1, with a public draft.
        estuary = self._manuscript(author_2, "Iron Estuary", "M. Halvorsen", series=a2_clockwork)
        estuary_public = self._draft(estuary, "Public Sample", is_public=True)
        self._chapter(
            estuary_public,
            author_2,
            position=1,
            title="River Gate",
            status=ChapterStatus.PUBLISHED,
            revisions=["# River Gate\n\nBarges queued beneath the iron arch until slack water."],
        )

        # Author 2: standalone private book for cross-author isolation checks.
        orchard = self._manuscript(author_2, "Winter Orchard", "M. Halvorsen", series=None)
        orchard_private = self._draft(orchard, "Private Draft")
        self._chapter(
            orchard_private,
            author_2,
            position=1,
            title="First Frost",
            status=ChapterStatus.PUBLISHED,
            revisions=["# First Frost\n\nSilver needles clung to the lowest apple boughs."],
        )

        return {
            "a1_clockwork": a1_clockwork,
            "a1_named_standalone": a1_named_standalone,
            "harbor": harbor,
            "beta_draft": beta_draft,
            "salt_engine": salt_engine,
            "lighthouse": lighthouse,
        }

    def _create_grants(self, users, items):
        author_1 = users["seed_author_1"]
        author_2 = users["seed_author_2"]
        reader_1 = users["seed_reader_1"]
        reader_2 = users["seed_reader_2"]
        reader_3 = users["seed_reader_3"]

        # Series-level reader access across Author 1's "Clockwork Tide" series.
        self._grant(reader_1, author_1, GrantRole.READER, series=items["a1_clockwork"])
        # Book-level reader access on a standalone book (does not leak to other standalones).
        self._grant(reader_2, author_1, GrantRole.READER, manuscript=items["lighthouse"])
        # Series-level reader access on the series literally named "Standalone" (roadmap D7).
        self._grant(reader_2, author_1, GrantRole.READER, series=items["a1_named_standalone"])
        # Draft-level reader access on one draft only.
        self._grant(reader_3, author_1, GrantRole.READER, draft=items["beta_draft"])
        # Revoked book-level grant to exercise immediate lockout.
        self._grant(
            reader_3,
            author_1,
            GrantRole.READER,
            manuscript=items["salt_engine"],
            revoked=True,
        )
        # Co-author access on Harbor of Brass.
        self._grant(author_2, author_1, GrantRole.AUTHOR, manuscript=items["harbor"])

    def _grant(
        self,
        user,
        granted_by,
        role,
        *,
        series=None,
        manuscript=None,
        draft=None,
        revoked=False,
    ):
        if revoked:
            exists = Grant.objects.filter(
                user=user,
                series=series,
                manuscript=manuscript,
                draft=draft,
                revoked_at__isnull=False,
            ).exists()
            if not exists:
                Grant.objects.create(
                    user=user,
                    series=series,
                    manuscript=manuscript,
                    draft=draft,
                    role=role,
                    granted_by=granted_by,
                    revoked_at=timezone.now(),
                )
            return

        Grant.objects.get_or_create(
            user=user,
            series=series,
            manuscript=manuscript,
            draft=draft,
            revoked_at__isnull=True,
            defaults={"role": role, "granted_by": granted_by},
        )

    def _series(self, owner, name):
        series = Series.objects.filter(owner=owner, name__iexact=name).first()
        if series is None:
            series = Series.objects.create(owner=owner, name=name)
        return series

    def _manuscript(self, owner, title, pen_name, *, series):
        manuscript, _ = Manuscript.objects.get_or_create(
            owner=owner,
            title=title,
            defaults={"series": series, "pen_name": pen_name},
        )
        return manuscript

    def _draft(
        self, manuscript, name, *, is_public=False, downloads_enabled=False, force_hidden=False
    ):
        defaults = {
            "is_public": is_public,
            "downloads_enabled": downloads_enabled,
            "force_hidden_at": timezone.now() if force_hidden else None,
        }
        draft, _ = Draft.objects.get_or_create(
            manuscript=manuscript,
            name=name,
            defaults=defaults,
        )
        return draft

    def _chapter(self, draft, author, *, position, title, status, revisions):
        chapter, _ = Chapter.objects.get_or_create(
            draft=draft,
            position=position,
            defaults={"title": title, "status": status},
        )
        latest = None
        for number, markdown in enumerate(revisions, start=1):
            latest, _ = ChapterRevision.objects.get_or_create(
                chapter=chapter,
                number=number,
                defaults={"markdown": markdown, "created_by": author},
            )
        if latest is not None and chapter.current_revision_id != latest.id:
            chapter.current_revision = latest
            chapter.save(update_fields=["current_revision"])
        return chapter
