from unittest.mock import patch, MagicMock
from django.test import TestCase

from subscriptions.models import Subscription
from events.models import Event
from deliveries.models import Delivery
from deliveries.services import attempt_delivery


class DeliveryTests(TestCase):
    def setUp(self):
        self.sub = Subscription.objects.create(destination_url="https://example.test/hook")
        self.event = Event.objects.create(event_type="order.created", payload={"order_id": 1})
        self.delivery = Delivery.objects.create(event=self.event, subscription=self.sub)

    @patch("deliveries.services.httpx.post")
    def test_successful_delivery_marks_status_delivered(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200)

        attempt_delivery(self.delivery)
        self.delivery.refresh_from_db()

        self.assertEqual(self.delivery.status, Delivery.Status.DELIVERED)
        self.assertEqual(self.delivery.attempts, 1)
        self.assertIsNone(self.delivery.last_error)

    @patch("deliveries.services.httpx.post")
    def test_5xx_response_schedules_retry(self, mock_post):
        mock_post.return_value = MagicMock(status_code=503)

        attempt_delivery(self.delivery)
        self.delivery.refresh_from_db()

        self.assertEqual(self.delivery.status, Delivery.Status.PENDING)
        self.assertEqual(self.delivery.attempts, 1)
        self.assertIsNotNone(self.delivery.next_retry_at)
        self.assertIn("503", self.delivery.last_error)

    @patch("deliveries.services.httpx.post")
    def test_4xx_response_fails_without_retry(self, mock_post):
        mock_post.return_value = MagicMock(status_code=404)

        attempt_delivery(self.delivery)
        self.delivery.refresh_from_db()

        self.assertEqual(self.delivery.status, Delivery.Status.FAILED)
        self.assertIsNone(self.delivery.next_retry_at)

    @patch("deliveries.services.httpx.post")
    def test_max_attempts_marks_failed(self, mock_post):
        mock_post.return_value = MagicMock(status_code=500)

        for _ in range(3):
            attempt_delivery(self.delivery)
            self.delivery.refresh_from_db()

        self.assertEqual(self.delivery.attempts, 3)
        self.assertEqual(self.delivery.status, Delivery.Status.FAILED)
        self.assertIsNone(self.delivery.next_retry_at)