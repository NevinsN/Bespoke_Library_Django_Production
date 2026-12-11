from argparse import BooleanOptionalAction

from django.core.management.base import BaseCommand, CommandError

from accounts.models import User


class Command(BaseCommand):
    help = "Make someone an admin or author, or take that away."

    def add_arguments(self, parser):
        parser.add_argument("username")
        # BooleanOptionalAction also creates --no-admin and --no-author.
        parser.add_argument("--admin", action=BooleanOptionalAction, help="Can use the admin site")
        parser.add_argument("--author", action=BooleanOptionalAction, help="Can create books")

    def handle(self, *args, username, admin, author, **options):
        if admin is None and author is None:
            raise CommandError("Say what to change: --admin, --no-admin, --author or --no-author.")
        try:
            user = User.objects.get_by_natural_key(username)
        except User.DoesNotExist:
            raise CommandError(f'There is no user called "{username}".') from None

        changed = []
        if admin is not None:
            user.is_staff = admin
            changed.append("is_staff")
        if author is not None:
            user.is_author = author
            changed.append("is_author")
        user.save(update_fields=changed)

        self.stdout.write(
            f"{user.username}: admin {'yes' if user.is_staff else 'no'}, "
            f"author {'yes' if user.is_author else 'no'}"
        )
