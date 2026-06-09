from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import RegionPlaylist, SpotifyProfile

User = get_user_model()


def _json_error(message: str, *, status: int = 400, **extra) -> JsonResponse:
    payload: dict[str, Any] = {"ok": False, "error": message}
    if extra:
        payload.update(extra)
    return JsonResponse(payload, status=status)


def _require_auth(request: HttpRequest) -> None:
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication required")


def _require_json(request: HttpRequest) -> dict[str, Any]:
    if hasattr(request, "json"):
        return request.json  # type: ignore[attr-defined]
    try:
        raw = request.body.decode("utf-8")
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


# ---- Compatibility: request.json shim ----
# Django does not provide request.json by default in plain setups.
# Other apps in this repo used the same shim pattern.

if not hasattr(HttpRequest, "json"):

    def _get_request_json(self: HttpRequest):
        try:
            raw = self.body.decode("utf-8")
            return json.loads(raw) if raw else {}
        except Exception:
            return {}

    HttpRequest.json = property(_get_request_json)  # type: ignore[attr-defined]


@require_GET
def my_spotify_profile(request: HttpRequest) -> JsonResponse:
    """Return the authenticated user's Spotify profile (if linked)."""
    _require_auth(request)

    profile = SpotifyProfile.objects.filter(user=request.user).first()
    if not profile:
        return JsonResponse({"ok": True, "profile": None})

    return JsonResponse(
        {
            "ok": True,
            "profile": {
                "spotify_user_id": profile.spotify_user_id,
                "spotify_username": profile.spotify_username,
                "profile_url": profile.profile_url,
                "linked_at": profile.linked_at,
            },
        }
    )


@require_POST
@csrf_exempt
@transaction.atomic
def link_spotify_profile(request: HttpRequest) -> JsonResponse:
    """Link or update user's Spotify profile.

    Expected JSON body:
    - spotify_user_id: str (required, unique)
    - spotify_username: str (required)
    - profile_url: str (required)

    Creates or updates SpotifyProfile for the current user.
    """

    _require_auth(request)
    body = _require_json(request)

    spotify_user_id = body.get("spotify_user_id")
    spotify_username = body.get("spotify_username")
    profile_url = body.get("profile_url")

    if not spotify_user_id:
        return _json_error("spotify_user_id is required", status=400)
    if not spotify_username:
        return _json_error("spotify_username is required", status=400)
    if not profile_url:
        return _json_error("profile_url is required", status=400)

    spotify_user_id = str(spotify_user_id).strip()
    spotify_username = str(spotify_username).strip()
    profile_url = str(profile_url).strip()

    if not spotify_user_id:
        return _json_error("spotify_user_id cannot be blank", status=400)
    if not spotify_username:
        return _json_error("spotify_username cannot be blank", status=400)
    if not profile_url:
        return _json_error("profile_url cannot be blank", status=400)

    try:
        profile, created = SpotifyProfile.objects.get_or_create(
            user=request.user,
            defaults={
                "spotify_user_id": spotify_user_id,
                "spotify_username": spotify_username,
                "profile_url": profile_url,
            },
        )
        if not created:
            # Keep spotify_user_id in sync.
            profile.spotify_user_id = spotify_user_id
            profile.spotify_username = spotify_username
            profile.profile_url = profile_url
            profile.save(update_fields=["spotify_user_id", "spotify_username", "profile_url"])
    except IntegrityError:
        # spotify_user_id unique constraint violated (already linked to another user)
        return _json_error("spotify_user_id already linked to another account", status=409)

    return JsonResponse(
        {
            "ok": True,
            "profile": {
                "spotify_user_id": spotify_user_id,
                "spotify_username": spotify_username,
                "profile_url": profile_url,
                "created": created,
            },
        }
    )


@require_GET
def my_region_playlists(request: HttpRequest) -> JsonResponse:
    """List playlists created by the authenticated user."""
    _require_auth(request)

    qs = (
        RegionPlaylist.objects.filter(created_by=request.user)
        .select_related("region")
        .order_by("-id")
    )

    data = [
        {
            "id": p.id,
            "spotify_playlist_id": p.spotify_playlist_id,
            "region": {
                "id": p.region_id,
                "country": p.region.country,
                "county": p.region.county,
                "landmarks": p.region.landmarks,
            },
            "created_at": getattr(p, "created_at", None),
        }
        for p in qs
    ]

    return JsonResponse({"ok": True, "playlists": data})


@require_POST
@csrf_exempt
@transaction.atomic
def create_region_playlist(request: HttpRequest) -> JsonResponse:
    """Create a RegionPlaylist for a region by spotify_playlist_id.

    Expected JSON body:
    - region_id: int (required)
    - spotify_playlist_id: str (required)

    Server-side: verifies region exists via FK assignment.
    """
    _require_auth(request)
    body = _require_json(request)

    region_id = body.get("region_id")
    spotify_playlist_id = body.get("spotify_playlist_id")

    if region_id is None:
        return _json_error("region_id is required", status=400)
    if not spotify_playlist_id:
        return _json_error("spotify_playlist_id is required", status=400)

    try:
        region_id = int(region_id)
    except (TypeError, ValueError):
        return _json_error("region_id must be an integer", status=400)

    spotify_playlist_id = str(spotify_playlist_id).strip()
    if not spotify_playlist_id:
        return _json_error("spotify_playlist_id cannot be blank", status=400)

    # Create playlist record. If region_id invalid, FK constraint will raise.
    try:
        playlist = RegionPlaylist.objects.create(
            region_id=region_id,
            spotify_playlist_id=spotify_playlist_id,
            created_by=request.user,
        )
    except IntegrityError:
        return _json_error("Could not create playlist (invalid region_id?)", status=400)

    return JsonResponse(
        {
            "ok": True,
            "playlist": {
                "id": playlist.id,
                "region_id": playlist.region_id,
                "spotify_playlist_id": playlist.spotify_playlist_id,
            },
        },
        status=201,
    )

