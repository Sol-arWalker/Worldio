from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse, HttpRequest
from django.views.decorators.http import require_GET, require_POST

from .models import AvatarAsset, AvatarPosition, AvatarUnlock, UserAvatar
from maps.models import Region

User = get_user_model()


def _json_error(message: str, *, status: int = 400, **extra) -> JsonResponse:
    payload: dict[str, Any] = {"ok": False, "error": message}
    if extra:
        payload.update(extra)
    return JsonResponse(payload, status=status)


def _require_auth(request: HttpRequest) -> None:
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        raise PermissionDenied("Authentication required")


def _request_json(request: HttpRequest) -> dict[str, Any]:
    if hasattr(request, "json"):
        return request.json  # type: ignore[attr-defined]

    try:
        raw = request.body.decode("utf-8")
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


def _ensure_user_avatar(user) -> UserAvatar:
    avatar, _ = UserAvatar.objects.get_or_create(user=user)
    return avatar


def _asset_basic(asset: AvatarAsset) -> dict[str, Any]:
    return {
        "id": asset.id,
        "name": asset.name,
        "category": asset.category,
        "unlock_condition": asset.unlock_condition,
        "image_url": getattr(asset.image, "url", None),
    }


@require_GET
def my_avatar(request) -> JsonResponse:
    """Return current user's avatar selection + unlock/status + position."""
    _require_auth(request)

    avatar = UserAvatar.objects.select_related(
        "base", "outfit", "accessory", "active_emote"
    ).filter(user=request.user).first()

    if not avatar:
        avatar = _ensure_user_avatar(request.user)

    unlocked_ids = set(
        AvatarUnlock.objects.filter(user=request.user).values_list("asset_id", flat=True)
    )

    # Current position (optional)
    pos = AvatarPosition.objects.filter(user=request.user).select_related("region").first()

    return JsonResponse(
        {
            "ok": True,
            "user_avatar": {
                "base_id": avatar.base_id,
                "outfit_id": avatar.outfit_id,
                "accessory_id": avatar.accessory_id,
                "active_emote_id": avatar.active_emote_id,
                "updated_at": avatar.updated_at,
            },
            "position": (
                {
                    "region_id": pos.region_id,
                    "country": pos.region.country,
                    "county": pos.region.county,
                    "landmarks": pos.region.landmarks,
                    "lat": pos.lat,
                    "lng": pos.lng,
                    "emote": pos.emote,
                    "updated_at": pos.updated_at,
                }
                if pos
                else None
            ),
            "unlock": {
                "unlocked_asset_ids": sorted(unlocked_ids),
            },
        }
    )


@require_POST
@transaction.atomic
def set_avatar_parts(request) -> JsonResponse:
    """Set avatar parts.

    JSON body:
    - base_id (optional)
    - outfit_id (optional)
    - accessory_id (optional)
    - active_emote_id (optional)

    Rules:
    - only current user is allowed
    - non-base categories require unlock
    - emote requires unlock
    - asset category must match field
    """
    _require_auth(request)

    body = _request_json(request)

    avatar = _ensure_user_avatar(request.user)

    updates: dict[str, int | None] = {
        "base_id": None,
        "outfit_id": None,
        "accessory_id": None,
        "active_emote_id": None,
    }

    def _parse_id(v):
        if v is None:
            return None
        try:
            return int(v)
        except (TypeError, ValueError):
            raise ValueError("id must be an integer")

    if "base_id" in body:
        updates["base_id"] = _parse_id(body.get("base_id"))
    if "outfit_id" in body:
        updates["outfit_id"] = _parse_id(body.get("outfit_id"))
    if "accessory_id" in body:
        updates["accessory_id"] = _parse_id(body.get("accessory_id"))
    if "active_emote_id" in body:
        updates["active_emote_id"] = _parse_id(body.get("active_emote_id"))

    # Validate assets
    requested_asset_ids = [
        v for v in [updates["base_id"], updates["outfit_id"], updates["accessory_id"], updates["active_emote_id"]] if v
    ]

    assets = AvatarAsset.objects.filter(id__in=requested_asset_ids)
    assets_map = {a.id: a for a in assets}

    missing = sorted(set(requested_asset_ids) - set(assets_map.keys()))
    if missing:
        return _json_error("One or more asset ids not found", status=404, missing=missing)

    unlocked_ids = set(
        AvatarUnlock.objects.filter(user=request.user, asset_id__in=requested_asset_ids).values_list(
            "asset_id", flat=True
        )
    )

    def _check_category(asset_id: int, expected_category: str, field: str):
        asset = assets_map[asset_id]
        if asset.category != expected_category:
            raise PermissionDenied(f"{field} must be a {expected_category} asset")
        return asset

    # base: optional; if set must be base
    if updates["base_id"]:
        _check_category(updates["base_id"], "base", "base_id")

    for field, cat in [
        ("outfit_id", "outfit"),
        ("accessory_id", "accessory"),
        ("active_emote_id", "emote"),
    ]:
        asset_id = updates[field.replace("_id", "_id") if False else field]  # no-op to satisfy linter

    # Validate each field explicitly
    if updates["outfit_id"]:
        _check_category(updates["outfit_id"], "outfit", "outfit_id")
        if updates["outfit_id"] not in unlocked_ids:
            return _json_error("outfit_id is not unlocked", status=403)

    if updates["accessory_id"]:
        _check_category(updates["accessory_id"], "accessory", "accessory_id")
        if updates["accessory_id"] not in unlocked_ids:
            return _json_error("accessory_id is not unlocked", status=403)

    if updates["active_emote_id"]:
        _check_category(updates["active_emote_id"], "emote", "active_emote_id")
        if updates["active_emote_id"] not in unlocked_ids:
            return _json_error("active_emote_id is not unlocked", status=403)

    # Apply updates
    for attr, value in [
        ("base_id", updates["base_id"]),
        ("outfit_id", updates["outfit_id"]),
        ("accessory_id", updates["accessory_id"]),
        ("active_emote_id", updates["active_emote_id"]),
    ]:
        if attr in body or value is not None:
            setattr(avatar, attr, value)

    avatar.save(update_fields=["base", "outfit", "accessory", "active_emote", "updated_at"])

    return JsonResponse({"ok": True, "user_avatar": "updated"})


@require_POST
@transaction.atomic
def update_position(request) -> JsonResponse:
    """Update avatar position.

    JSON body:
    - region_id (required)
    - lat (required)
    - lng (required)
    - emote (optional string)
    """
    _require_auth(request)

    body = _request_json(request)

    region_id = body.get("region_id")
    lat = body.get("lat")
    lng = body.get("lng")
    emote = body.get("emote", "")

    if region_id is None or lat is None or lng is None:
        return _json_error("region_id, lat, lng are required", status=400)

    try:
        region_id = int(region_id)
        lat = float(lat)
        lng = float(lng)
    except (TypeError, ValueError):
        return _json_error("region_id must be int; lat/lng must be numbers", status=400)

    region = Region.objects.filter(id=region_id).first()
    if not region:
        return _json_error("Region not found", status=404)

    pos, _ = AvatarPosition.objects.get_or_create(user=request.user, defaults={"region": region, "lat": lat, "lng": lng})

    pos.region = region
    pos.lat = lat
    pos.lng = lng
    pos.emote = emote or ""
    pos.save(update_fields=["region", "lat", "lng", "emote", "updated_at"])

    return JsonResponse(
        {
            "ok": True,
            "position": {
                "region_id": pos.region_id,
                "lat": pos.lat,
                "lng": pos.lng,
                "emote": pos.emote,
                "updated_at": pos.updated_at,
            },
        }
    )


@require_GET
def unlocked_assets(request, category: str | None = None) -> JsonResponse:
    """List assets unlocked by the user.

    Optional query param:
    - category (base|outfit|accessory|emote)
    """
    _require_auth(request)

    cat = request.GET.get("category") if category is None else category
    if cat is not None and cat not in {"base", "outfit", "accessory", "emote", "hat"}:
        return _json_error("Invalid category", status=400)

    unlocked = AvatarUnlock.objects.filter(user=request.user).select_related("asset")

    qs = [u.asset for u in unlocked]
    if cat:
        qs = [a for a in qs if a.category == cat]

    return JsonResponse(
        {
            "ok": True,
            "assets": [_asset_basic(a) for a in qs],
            "count": len(qs),
        }
    )


@require_POST
@transaction.atomic
def unlock_asset(request) -> JsonResponse:
    """Unlock an avatar asset.

    JSON body:
    - asset_id (required)
    - source (optional: trophy|region|event)

    Notes:
    This endpoint is server-authoritative. In production you’d likely
    remove it from the public API and call it from trusted services.
    """
    _require_auth(request)

    body = _request_json(request)
    asset_id = body.get("asset_id")
    source = body.get("source", "event")

    if asset_id is None:
        return _json_error("asset_id is required", status=400)

    try:
        asset_id = int(asset_id)
    except (TypeError, ValueError):
        return _json_error("asset_id must be an integer", status=400)

    if source not in {"trophy", "region", "event"}:
        return _json_error("Invalid source", status=400)

    asset = AvatarAsset.objects.filter(id=asset_id).first()
    if not asset:
        return _json_error("Asset not found", status=404)

    obj, created = AvatarUnlock.objects.get_or_create(
        user=request.user,
        asset=asset,
        defaults={"source": source},
    )

    # If it existed already, don't change unlocked_at, but we can keep source as-is.
    if not created:
        return JsonResponse({"ok": True, "unlocked": False, "asset": _asset_basic(asset)})

    return JsonResponse({"ok": True, "unlocked": True, "asset": _asset_basic(asset)}, status=201)


# Compatibility shim: provide request.json when missing (Django versions w/o it)
if not hasattr(HttpRequest, "json"):

    def _get_request_json(self: HttpRequest):
        try:
            raw = self.body.decode("utf-8")
            return json.loads(raw) if raw else {}
        except Exception:
            return {}

    HttpRequest.json = property(_get_request_json)  # type: ignore[attr-defined]

