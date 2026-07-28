from django.core.management.base import BaseCommand
from django.utils import timezone

from deliveries.models import Delivery
from deliveries.services import attempt_delivery


class Command(BaseCommand):
    help = "Retries pending deliveries whose next_retry_at has passed."

    def handle(self, *args, **options):
        pending = Delivery.objects.filter(
            status=Delivery.Status.PENDING,
            next_retry_at__lte=timezone.now(),
        )
        count = pending.count()
        for delivery in pending:
            attempt_delivery(delivery)

        self.stdout.write(self.style.SUCCESS(f"Processed {count} deliveries."))