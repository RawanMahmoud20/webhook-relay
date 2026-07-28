from deliveries.models import Delivery
from deliveries.services import attempt_delivery
from subscriptions.models import Subscription


def route_event(event):
    subs = Subscription.objects.filter(
        is_active=True,
        event_types__event_type=event.event_type,
    ).distinct()

    deliveries = [
        Delivery(event=event, subscription=sub)
        for sub in subs
    ]
    Delivery.objects.bulk_create(deliveries)

    for delivery in deliveries:
        attempt_delivery(delivery)

    return deliveries