from django.db import models
from django.conf import settings

class Trophy(models.Model):
    name = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    badge_image = models.ImageField(
        upload_to="trophies/",
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
    
class UserTrophy(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )

    trophy = models.ForeignKey(
        Trophy,
        on_delete=models.CASCADE,
    )

    awarded_at = models.DateTimeField(auto_now_add=True)

    # No `claims` app exists in this project, so store the related claim
    # identifier instead of a FK.
    region_claim_id = models.BigIntegerField(null=True, blank=True)

