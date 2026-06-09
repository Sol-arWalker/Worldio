from django.db import models
from django.conf import settings


class SpotifyProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spotify_profile",
    )

    spotify_user_id = models.CharField(max_length=255, unique=True)
    spotify_username = models.CharField(max_length=255)

    profile_url = models.URLField()
    linked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.spotify_username)


class RegionPlaylist(models.Model):
    # Region model appears to live in `maps.Region` (not `regions.Region`).
    # Using the correct app label avoids runtime import errors.
    region = models.ForeignKey("maps.Region", on_delete=models.CASCADE)

    spotify_playlist_id = models.CharField(max_length=255)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="region_playlists",
    )

    def __str__(self):
        return f"{self.spotify_playlist_id}"
