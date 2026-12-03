from django.core.management.base import BaseCommand

from faces.engine import get_app


class Command(BaseCommand):
    help = "Download and load the InsightFace model (run once at build/deploy time)."

    def handle(self, *args, **options):
        get_app()
        self.stdout.write(self.style.SUCCESS("Model ready."))
