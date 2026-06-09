from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET

from .models import RegionClaim, StoryView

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


def _int(v: Any, default: int = 0) -> int:
    try:
        return int(v)
    except Exception:
        return default


@require_GET
def summary(request: HttpRequest) -> JsonResponse:
    """Analytical summary endpoint.

    Returns arithmetic counts derived from tracking tables:
    - regions_claimed: number of unique regions claimed by the current user
    - stories_viewed: number of unique stories viewed by the current user
    - trophies_earned: number of trophies earned by the current user

    Note: trophies are tracked in the trophies app; claims/views are tracked here.
    """

    _require_auth(request)

    user = request.user

    regions_claimed = RegionClaim.objects.filter(user=user).count()
    stories_viewed = StoryView.objects.filter(user=user).count()

    # trophies are already linked via UserTrophy in trophies app
    try:
        from trophies.models import UserTrophy

        trophies_earned = UserTrophy.objects.filter(user=user).count()
    except Exception:
        trophies_earned = 0

    return JsonResponse(
        {
            "ok": True,
            "summary": {
                "regions_claimed": regions_claimed,
                "stories_viewed": stories_viewed,
                "trophies_earned": trophies_earned,
            },
        }
    )

