from django.db import models
from django.conf import settings
# Create your models here.
class AvatarAsset(models.Model):
    name = models.CharField(max_length=100)

    image = models.ImageField(upload_to="avatar_assets/")

    category = models.CharField(
        max_length=50,
        choices=[
            ("base", "Base Character"),
            ("hat", "Hat"),
            ("outfit", "Outfit"),
            ("emote", "Emote"),
            ("accessory", "Accessory"),
        ]
    )

    unlock_condition = models.CharField(
        max_length=100,
        blank=True
    )

    def __str__(self):
        return self.name
    
class UserAvatar(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="avatar",
    )

    base = models.ForeignKey(
        AvatarAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="base_users",
    )

    outfit = models.ForeignKey(
        AvatarAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="outfit_users",
    )

    accessory = models.ForeignKey(
        AvatarAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accessory_users",
    )

    active_emote = models.ForeignKey(
        AvatarAsset,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="emote_users",
    )

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.user)

    
class AvatarPosition(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="avatar_positions",
    )

    # Region model is in `maps.Region` in this codebase.
    region = models.ForeignKey("maps.Region", on_delete=models.CASCADE)

    lat = models.FloatField()
    lng = models.FloatField()

    emote = models.CharField(max_length=50, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user_id} @ ({self.lat}, {self.lng})"
    

class AvatarUnlock(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="avatar_unlocks",
    )

    asset = models.ForeignKey(AvatarAsset, on_delete=models.CASCADE)

    unlocked_at = models.DateTimeField(auto_now_add=True)

    source = models.CharField(
        max_length=100,
        choices=[
            ("trophy", "Trophy"),
            ("region", "Region Visit"),
            ("event", "Event"),
        ],
    )

    def __str__(self):
        return f"{self.user_id} unlocked {self.asset_id} ({self.source})"
    
