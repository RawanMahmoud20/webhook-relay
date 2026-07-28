import uuid
from typing import Optional

from django.shortcuts import get_object_or_404
from ninja import Router, Schema

from common.encryption import encrypt_credential
from .models import Subscription, SubscriptionEventType


router = Router()


class SubscriptionIn(Schema):
    destination_url: str
    event_types: list[str]
    credential: Optional[str] = None


class SubscriptionOut(Schema):
    id: uuid.UUID
    destination_url: str
    secret: str
    is_active: bool


@router.post("", response=SubscriptionOut)
def create_subscription(request, data: SubscriptionIn):
    sub = Subscription.objects.create(
        destination_url=data.destination_url,
        credential_encrypted=(
            encrypt_credential(data.credential)
            if data.credential
            else None
        ),
    )

    for event_type in data.event_types:
        SubscriptionEventType.objects.create(
            subscription=sub,
            event_type=event_type,
        )

    return sub


@router.get("/{subscription_id}/deliveries")
def list_deliveries(request, subscription_id: uuid.UUID):
    sub = get_object_or_404(
        Subscription,
        id=subscription_id,
    )

    deliveries = sub.deliveries.all().order_by("-created_at")

    return [
        {
            "id": d.id,
            "event_id": d.event_id,
            "status": d.status,
            "attempts": d.attempts,
            "last_error": d.last_error,
        }
        for d in deliveries
    ]