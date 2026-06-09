from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.db.models import Exists, OuterRef
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Trophy, UserTrophy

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
# Some repos/configurations don't include request.json for plain Django.
if not hasattr(HttpRequest, "json"):

    def _get_request_json(self: HttpRequest):
        try:
            raw = self.body.decode("utf-8")
            return json.loads(raw) if raw else {}
        except Exception:
            return {}

    HttpRequest.json = property(_get_request_json)  # type: ignore[attr-defined]


@require_GET
def list_trophies(request: HttpRequest) -> JsonResponse:
    """List all trophies (optionally include whether the user has them).

    Query params:
    - mine=1 -> include `earned: bool` for the current user
    """
    include_mine = request.GET.get("mine") in {"1", "true", "True", "yes", "on"}

    trophies = Trophy.objects.all().order_by("-created_at")

    earned_ids: set[int] = set()
    if include_mine:
        _require_auth(request)
        earned_ids = set(
            UserTrophy.objects.filter(user=request.user).values_list("trophy_id", flat=True)
        )

    data = []
    for t in trophies:
        data.append(
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "badge_image": getattr(getattr(t, "badge_image", None), "url", None),
                "created_at": t.created_at,
                **({"earned": (t.id in earned_ids)} if include_mine else {}),
            }
        )

    return JsonResponse({"ok": True, "trophies": data})


@require_GET
def my_trophies(request: HttpRequest) -> JsonResponse:
    """List trophies earned by the authenticated user."""
    _require_auth(request)

    qs = (
        UserTrophy.objects.filter(user=request.user)
        .select_related("trophy")
        .order_by("-awarded_at")
    )

    data = [
        {
            "trophy_id": ut.trophy_id,
            "awarded_at": ut.awarded_at,
            "trophy": {
                "id": ut.trophy.id,
                "name": ut.trophy.name,
                "description": ut.trophy.description,
                "badge_image": getattr(getattr(ut.trophy, "badge_image", None), "url", None),
                "created_at": ut.trophy.created_at,
            },
        }
        for ut in qs
    ]

    return JsonResponse({"ok": True, "my_trophies": data})


@require_POST
@csrf_exempt
def claim_trophy(request: HttpRequest) -> JsonResponse:
    """Award a trophy to the authenticated user.

    Expected JSON body:
    - trophy_id: int (required)
    - region_claim_id: int (optional; stored into UserTrophy.region_claim_id)

    Notes:
    - Server-authoritative: this endpoint does not compute eligibility.
      It simply creates the UserTrophy record if it doesn't already exist.
    """

    _require_auth(request)
    body = _require_json(request)

    trophy_id = body.get("trophy_id")
    if trophy_id is None:
        return _json_error("trophy_id is required", status=400)

    try:
        trophy_id = int(trophy_id)
    except (TypeError, ValueError):
        return _json_error("trophy_id must be an integer", status=400)

    region_claim_id = body.get("region_claim_id")
    if region_claim_id in {"", None}:
        region_claim_id_int = None
    else:
        try:
            region_claim_id_int = int(region_claim_id)
        except (TypeError, ValueError):
            return _json_error("region_claim_id must be an integer", status=400)

    trophy = Trophy.objects.filter(id=trophy_id).first()
    if not trophy:
        return _json_error("trophy not found", status=404)

    # Prevent duplicates for (user, trophy) using get_or_create-like behavior.
    existing = UserTrophy.objects.filter(user=request.user, trophy=trophy).first()
    if existing:
        return JsonResponse(
            {
                "ok": True,
                "awarded": False,
                "user_trophy": {
                    "trophy_id": existing.trophy_id,
                    "awarded_at": existing.awarded_at,
                    "region_claim_id": existing.region_claim_id,
                },
            }
        )

    try:
        ut = UserTrophy.objects.create(
            user=request.user,
            trophy=trophy,
            region_claim_id=region_claim_id_int,
        )
    except IntegrityError:
        # If there is a DB-level unique constraint later, handle gracefully.
        ut = UserTrophy.objects.filter(user=request.user, trophy=trophy).first()

    return JsonResponse(
        {
            "ok": True,
            "awarded": True,
            "user_trophy": {
                "trophy_id": ut.trophy_id,
                "awarded_at": ut.awarded_at,
                "region_claim_id": ut.region_claim_id,
            },
        },
        status=201,
    )


@require_GET
def availability(request: HttpRequest) -> JsonResponse:
    """Return a compact availability matrix for the current user.

    Response:
    - trophies: [{id, name, earned}]

    Auth required.
    """
    _require_auth(request)

    # Efficient `earned` computation.
    earned_subq = UserTrophy.objects.filter(user=request.user, trophy_id=OuterRef("pk"))
    trophies_qs = Trophy.objects.annotate(earned=Exists(earned_subq)).order_by("-created_at")

    data = [
        {
            "id": t.id,
            "name": t.name,
            "earned": bool(getattr(t, "earned")),
        }
        for t in trophies_qs
    ]

    return JsonResponse({"ok": True, "trophies": data})

