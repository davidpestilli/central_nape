from django.core.management.base import BaseCommand

from painel.fluxograma_services import seed_baseline_from_file


class Command(BaseCommand):
    help = "Publica no store (Supabase ou espelho local) os fluxogramas seed da versao 2026-10-07_6951eeb."

    def handle(self, *args, **options):
        result = seed_baseline_from_file()
        self.stdout.write(self.style.SUCCESS(json_dump(result)))


def json_dump(value):
    import json

    return json.dumps(value, ensure_ascii=False, indent=2)
