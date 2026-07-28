import uuid
import secrets
from django.db import models



def generate_secret():
    return secrets.token_hex(32)

class Subscription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    destination_url = models.URLField()
    secret = models.CharField(max_length=64, default=generate_secret)
    credential_encrypted = models.BinaryField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.destination_url} ({self.id})"


class SubscriptionEventType(models.Model):
    subscription = models.ForeignKey(
        Subscription, related_name="event_types", on_delete=models.CASCADE
    )
    event_type = models.CharField(max_length=100, db_index=True)

    class Meta:
        unique_together = ("subscription", "event_type")

    def __str__(self):
        return self.event_type