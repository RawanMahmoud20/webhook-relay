import json
from django.test import TestCase
from subscriptions.models import Subscription


class SubscriptionCreationTests(TestCase):
    def test_create_subscription_via_api(self):
        response = self.client.post(
            "/api/subscriptions",
            data=json.dumps({
                "destination_url": "https://example.com/webhook",
                "event_types": ["order.created", "order.cancelled"],
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("secret", data)
        self.assertTrue(data["is_active"])

        sub = Subscription.objects.get(id=data["id"])
        self.assertEqual(
            set(sub.event_types.values_list("event_type", flat=True)),
            {"order.created", "order.cancelled"},
        )

    def test_create_subscription_with_credential_is_encrypted(self):
        response = self.client.post(
            "/api/subscriptions",
            data=json.dumps({
                "destination_url": "https://example.com/webhook",
                "event_types": ["order.created"],
                "credential": "my-api-key",
            }),
            content_type="application/json",
        )
        data = response.json()
        sub = Subscription.objects.get(id=data["id"])
        self.assertIsNotNone(sub.credential_encrypted)
        self.assertNotIn(b"my-api-key", bytes(sub.credential_encrypted))