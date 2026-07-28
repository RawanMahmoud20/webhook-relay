from django.contrib import admin
from .models import Subscription, SubscriptionEventType

admin.site.register(Subscription)
admin.site.register(SubscriptionEventType)