from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Run migrate without asking any questions. The deploy's migration job uses it, "
        "because Azure's command-line tool can't pass arguments that start with a dash, "
        "such as --noinput. Without it, migrate can stop to ask a question, for example "
        "after a model is deleted, and a container with no keyboard would crash."
    )

    def handle(self, *args, **options):
        call_command("migrate", interactive=False, verbosity=options["verbosity"])
