from django.db import models
from django.conf import settings


# Create your models here.
class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ("message", "Message"),
        ("friend_request", "Friend Request"),
        ("system", "System"),
        ("warning", "Warning"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)

    title = models.CharField(max_length=100)
    message = models.TextField()

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.notification_type})"
