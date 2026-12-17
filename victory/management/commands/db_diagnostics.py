"""Print safe database connectivity facts (hostname and port only)."""

from django.core.management.base import BaseCommand

from victory.db_diagnostics import collect_database_diagnostics


class Command(BaseCommand):
    help = 'Check DATABASE_URL DNS, port and PostgreSQL connectivity safely.'

    def handle(self, *args, **options):
        data = collect_database_diagnostics()
        for key, value in data.items():
            self.stdout.write(f'{key}: {value}')
