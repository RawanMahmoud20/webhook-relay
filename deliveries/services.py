import json
import httpx
from django.utils import timezone
from datetime import timedelta
from common.encryption import decrypt_credential

from common.security import sign_payload
from .models import Delivery

RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3
TIMEOUT_SECONDS = 5.0


def attempt_delivery(delivery: Delivery) -> None:
    body = json.dumps(delivery.event.payload).encode()
    signature = sign_payload(body, delivery.subscription.secret)

    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Signature": f"sha256={signature}",
        "X-Webhook-Event-ID": str(delivery.event.id),
    }

    if delivery.subscription.credential_encrypted:
        cred = decrypt_credential(bytes(delivery.subscription.credential_encrypted))
        headers["Authorization"] = f"Bearer {cred}"
        
   


    delivery.attempts += 1

    try:
        response = httpx.post(
            delivery.subscription.destination_url,
            content=body,
            headers=headers,
            timeout=TIMEOUT_SECONDS,
        )
    except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as exc:
        delivery.last_error = f"connection error: {exc}"
        _schedule_retry_or_fail(delivery)
        delivery.save()
        return

    if response.status_code < 300:
        delivery.status = Delivery.Status.DELIVERED
        delivery.last_error = None
    elif response.status_code in RETRYABLE_STATUSES:
        delivery.last_error = f"http {response.status_code}"
        _schedule_retry_or_fail(delivery)
    else:
        delivery.status = Delivery.Status.FAILED
        delivery.last_error = f"http {response.status_code} (non-retryable)"

    delivery.save()


def _schedule_retry_or_fail(delivery: Delivery) -> None:
    if delivery.attempts >= MAX_ATTEMPTS:
        delivery.status = Delivery.Status.FAILED
        delivery.next_retry_at = None
    else:
        delay_seconds = 2 ** delivery.attempts
        delivery.next_retry_at = timezone.now() + timedelta(seconds=delay_seconds)
        delivery.status = Delivery.Status.PENDING