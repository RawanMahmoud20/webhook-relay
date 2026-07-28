from unittest.mock import patch
from django.test import TestCase
from subscriptions.models import Subscription, SubscriptionEventType
from events.models import Event
from events.services import route_event


class EventRoutingTests(TestCase):
    def setUp(self):
        self.matching_sub = Subscription.objects.create(destination_url="https://a.test/hook")
        SubscriptionEventType.objects.create(subscription=self.matching_sub, event_type="order.created")

        self.other_sub = Subscription.objects.create(destination_url="https://b.test/hook")
        SubscriptionEventType.objects.create(subscription=self.other_sub, event_type="order.cancelled")

    @patch("deliveries.services.httpx.post")
    def test_event_routes_only_to_matching_subscriptions(self, mock_post):
        mock_post.return_value.status_code = 200

        event = Event.objects.create(event_type="order.created", payload={"order_id": 1})
        deliveries = route_event(event)

        self.assertEqual(len(deliveries), 1)
        self.assertEqual(deliveries[0].subscription_id, self.matching_sub.id)

    @patch("deliveries.services.httpx.post")
    def test_inactive_subscription_is_not_matched(self, mock_post):
        mock_post.return_value.status_code = 200
        self.matching_sub.is_active = False
        self.matching_sub.save()

        event = Event.objects.create(event_type="order.created", payload={})
        deliveries = route_event(event)

        self.assertEqual(len(deliveries), 0)