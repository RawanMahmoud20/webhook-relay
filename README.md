## API

### Register a subscription
```http
POST /api/subscriptions
Content-Type: application/json

{
  "destination_url": "https://example.com/webhook",
  "event_types": ["order.created"],
  "credential": "optional-api-key"
}
```
Returns the subscription `id` and its `secret` — the secret is only ever returned here,
at creation time.

### Send an event
```http
POST /api/events
Content-Type: application/json

{
  "event_type": "order.created",
  "payload": {"order_id": 123}
}
```
Returns `matched_subscriptions`, the number of subscriptions the event was routed to.

### See what happened
```http
GET /api/subscriptions/{subscription_id}/deliveries
```
Returns each delivery's status, attempt count, and last error (if any).

## Security

- **HMAC-SHA256 signing**: every delivery carries `X-Webhook-Signature: sha256=<hex digest>`
  and `X-Webhook-Event-ID`. The signature is computed over the raw payload using the
  subscription's own secret (`HMAC-SHA256(payload, subscription_secret)`). Each subscription
  gets its own randomly generated secret (via Python's `secrets` module), giving **secret
  isolation between subscribers** — a compromised secret only affects one destination.
  Verification should use constant-time comparison (`hmac.compare_digest`), not `==`, to
  avoid timing attacks.
- **Credential encryption at rest**: an optional subscriber credential is encrypted using
  `cryptography`'s `Fernet` (symmetric AES) before being stored, and decrypted only when
  building the outgoing request's `Authorization` header. The encryption key is read from
  an environment variable and is never committed to source control.

## Delivery and retry policy

Each `Delivery` tracks: `status` (`pending` / `delivered` / `failed`), `attempts`,
`next_retry_at`, and `last_error`.

- **Retryable failures** — `429`, any `5xx`, timeouts, and connection errors — are treated
  as transient. The delivery is retried with exponential backoff (`2^attempts` seconds) up
  to `MAX_ATTEMPTS = 3`, after which it's marked `failed` permanently.
- **Non-retryable failures** — any other `4xx` — are marked `failed` immediately, since
  retrying a malformed or rejected request wastes time without changing the outcome.

Pending retries are picked up by a management command, intended to run on a schedule
(e.g. cron):
```bash
uv run python manage.py process_deliveries
```

## Testing

```bash
uv run python manage.py test
```

Covers: HMAC signing/verification (including tampering and wrong-secret cases), credential
encryption roundtrip, subscription creation via the API, event routing (including inactive
subscriptions), successful delivery, retry on 5xx, no retry on 4xx, and reaching max attempts.

## What I'd harden before production

- **Async delivery**: delivery currently runs synchronously inside the request that sends
  the event. A slow destination shouldn't block the caller — this belongs in a Celery task
  or similar queue.
- **Idempotency / replay protection**: signatures don't currently include a timestamp or
  nonce, so a captured request could in theory be replayed. Adding a timestamp to the signed
  payload and rejecting requests outside a short time window would close this gap.
- **Rate limiting** per subscription, to protect the relay from a misbehaving destination.
- **Structured logging/alerting** on repeated delivery failures.
- **Secret rotation** support (allowing two valid secrets during a rotation window).

## What I deliberately left out

- A full async task queue (Celery/Redis) — kept dependencies lean per the brief's
  constraints; the management-command approach keeps retries working without added
  infrastructure.
- Pagination on the deliveries list endpoint — out of scope for this assessment.
- Authentication on subscription creation — any caller can currently register a
  subscription; in a real system this would sit behind API-key or admin-protected access.