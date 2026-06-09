from django.urls import path

from . import views

urlpatterns = [
    # Spotify profile
    path("me/spotify/", views.my_spotify_profile, name="music-spotify-me"),
    path(
        "spotify/link/",
        views.link_spotify_profile,
        name="music-spotify-link",
    ),

    # Region playlists
    path(
        "me/region-playlists/",
        views.my_region_playlists,
        name="music-region-playlists-me",
    ),
    path(
        "region-playlists/create/",
        views.create_region_playlist,
        name="music-region-playlists-create",
    ),
]

