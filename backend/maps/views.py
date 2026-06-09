from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET

from .models import Region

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
    # Not currently used by maps endpoints, but kept for consistency.
    if hasattr(request, "json"):
        try:
            return request.json  # type: ignore[attr-defined]
        except Exception:
            return {}

    try:
        raw = request.body.decode("utf-8")
    except Exception:
        return {}
    try:
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


# ---- Public / lightweight endpoints ----


@require_GET
def regions(request: HttpRequest) -> JsonResponse:
    """List regions.

    Query params:
    - q: free text search across country/county/landmarks
    - limit: default 50, max 200
    - offset: default 0

    Note: Regions are lightweight and currently public.
    """
    limit = request.GET.get("limit", "50")
    offset = request.GET.get("offset", "0")
    q = (request.GET.get("q") or "").strip()

    try:
        limit_i = int(limit)
    except (TypeError, ValueError):
        return _json_error("limit must be an integer", status=400)

    try:
        offset_i = int(offset)
    except (TypeError, ValueError):
        return _json_error("offset must be an integer", status=400)

    if limit_i <= 0:
        return _json_error("limit must be > 0", status=400)
    if limit_i > 200:
        limit_i = 200
    if offset_i < 0:
        offset_i = 0

    qs = Region.objects.all().order_by("id")

    if q:
        qs = qs.filter(country__icontains=q) | qs.filter(county__icontains=q) | qs.filter(
            landmarks__icontains=q
        )

    total = qs.count()
    items = qs[offset_i : offset_i + limit_i]

    data = [
        {
            "id": r.id,
            "country": r.country,
            "county": r.county,
            "landmarks": r.landmarks,
        }
        for r in items
    ]

    return JsonResponse(
        {
            "ok": True,
            "total": total,
            "offset": offset_i,
            "limit": limit_i,
            "regions": data,
        }
    )


@require_GET
def region_detail(request: HttpRequest, region_id: int) -> JsonResponse:
    """Get a single region by id."""
    region = Region.objects.filter(id=region_id).first()
    if not region:
        return _json_error("Region not found", status=404)

    return JsonResponse(
        {
            "ok": True,
            "region": {
                "id": region.id,
                "country": region.country,
                "county": region.county,
                "landmarks": region.landmarks,
            },
        }
    )


@require_GET
def search_landmarks(request: HttpRequest) -> JsonResponse:
    """Search regions by landmarks.

    Query params:
    - q: required
    - limit: default 25, max 100

    Returns top matches ordered by id.
    """
    q = (request.GET.get("q") or "").strip()
    if not q:
        return _json_error("q is required", status=400)

    limit = request.GET.get("limit", "25")
    try:
        limit_i = int(limit)
    except (TypeError, ValueError):
        return _json_error("limit must be an integer", status=400)

    if limit_i <= 0:
        return _json_error("limit must be > 0", status=400)
    if limit_i > 100:
        limit_i = 100

    qs = Region.objects.filter(landmarks__icontains=q).order_by("id")
    items = qs[:limit_i]

    return JsonResponse(
        {
            "ok": True,
            "query": q,
            "regions": [
                {
                    "id": r.id,
                    "country": r.country,
                    "county": r.county,
                    "landmarks": r.landmarks,
                }
                for r in items
            ],
        }
    )

