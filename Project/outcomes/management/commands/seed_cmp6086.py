from django.core.management.base import BaseCommand
from outcomes.management.commands.seed_courses import ensure_courses_seeded


def ensure_cmp6086_seeded():
    return ensure_courses_seeded()["CMP6086"]


class Command(BaseCommand):
    help = "Seed CMP6086 (and CMP1048) default CourseConfig and ClassSection"

    def handle(self, *args, **options):
        cfg, sec = ensure_cmp6086_seeded()
        self.stdout.write(self.style.SUCCESS(f"Seeded {cfg} and {sec}"))
