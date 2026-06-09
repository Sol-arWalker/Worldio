from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


class Story(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="stories"
    )

    image = models.ImageField(upload_to="stories/")

    caption = models.CharField(
        max_length=250,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField(
        default=timezone.now() + timedelta(hours=24)
    )

    VISIBILITY_FRIENDS = "friends"
    VISIBILITY_PUBLIC = "public"

    VISIBILITY_CHOICES = [
        (VISIBILITY_FRIENDS, "Friends Only"),
        (VISIBILITY_PUBLIC, "Public"),
    ]

    visibility = models.CharField(
        max_length=20,
        choices=VISIBILITY_CHOICES,
        default=VISIBILITY_FRIENDS,
    )

    def __str__(self):
        return f"{self.user.username}'s Story"