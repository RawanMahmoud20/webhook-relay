from ninja import NinjaAPI

api = NinjaAPI(title="Webhook Relay", version="1.0.0")

api.add_router("/subscriptions", "subscriptions.api.router")
api.add_router("/events", "events.api.router")
# api.add_router("/deliveries", "deliveries.api.router")