from django.urls import path

from . import views

urlpatterns = [
    path("notifications/", views.list_notifications, name="notifications-list"),
    path("notifications/mark-read/", views.mark_read, name="notifications-mark-read"),

    # Optional/utility endpoint (requires auth in current implementation)
    path("notifications/create/", views.create_notification, name="notifications-create"),
]

