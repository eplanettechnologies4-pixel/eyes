from django.core.management.base import BaseCommand

from apps.notifications.services import generate_clinic_notifications


class Command(BaseCommand):
    help = "Generate clinic notifications for due follow-ups, low stock, expiring stock, and upcoming appointments."

    def handle(self, *args, **options):
        count = generate_clinic_notifications()
        self.stdout.write(self.style.SUCCESS(f"Generated {count} notification batch(es)."))
