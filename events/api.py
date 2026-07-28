from ninja import Router, Schema
from typing import Any
from .models import Event
from .services import route_event

router = Router()


class EventIn(Schema):
    event_type: str
    payload: dict[str, Any]


@router.post("")
def create_event(request, data: EventIn):
    event = Event.objects.create(
        event_type=data.event_type,
        payload=data.payload,
    )
    deliveries = route_event(event)
    return {
        "event_id": event.id,
        "event_type": event.event_type,
        "matched_subscriptions": len(deliveries),
    }