import uuid 
# if i want make multiple servers  uuid is best rather than auto increment id because it is unique across all servers
from django.db import models
from django.utils import timezone


class Delivery(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        DELIVERED = "delivered", "Delivered"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        "events.Event", related_name="deliveries", on_delete=models.CASCADE
    )
    subscription = models.ForeignKey(
        "subscriptions.Subscription", related_name="deliveries", on_delete=models.CASCADE
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    attempts = models.IntegerField(default=0)
    next_retry_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "next_retry_at"]),
        ]
        verbose_name_plural = "Deliveries"
    def __str__(self):
        return f"{self.subscription_id} -> {self.event_id} ({self.status})"