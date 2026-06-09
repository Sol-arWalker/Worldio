from __future__ import annotations

from django.conf import settings
from django.db import models


class RegionClaim(models.Model):
    """Tracks when a user claims a region (server-authoritative)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="region_claims",
    )

    # Keep as integer FK-less reference because existing Region model is in maps app
    # and this analytics app should remain decoupled.
    region_id = models.BigIntegerField()

    claimed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "region_id")
        indexes = [
            models.Index(fields=["region_id"]),
            models.Index(fields=["user"]),
        ]


class StoryView(models.Model):
    """Tracks when a user views a story."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="story_views",
    )

    story_id = models.BigIntegerField()

    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "story_id")
        indexes = [
            models.Index(fields=["story_id"]),
            models.Index(fields=["user"]),
        ]

