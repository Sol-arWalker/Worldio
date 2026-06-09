from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import Accounts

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


# ---- Compatibility: request.json shim (if not available) ----
if not hasattr(HttpRequest, "json"):

    def _get_request_json(self: HttpRequest):
        try:
            raw = self.body.decode("utf-8")
            return json.loads(raw) if raw else {}
        except Exception:
            return {}

    HttpRequest.json = property(_get_request_json)  # type: ignore[attr-defined]


def _account_payload(acc: Accounts) -> dict[str, Any]:
    return {
        "id": acc.id,
        "account_user_id": acc.account_id,
        "username": getattr(acc.account, "username", None),
        "is_active": acc.is_active,
    }


@require_GET
def me(request: HttpRequest) -> JsonResponse:
    """Return the current user's lightweight account linkage state."""
    _require_auth(request)

    acc = Accounts.objects.filter(account=request.user).first()
    if not acc:
        return JsonResponse({"ok": True, "account": None})

    # Ensure username is available if needed
    return JsonResponse({"ok": True, "account": _account_payload(acc)})


@require_POST
@csrf_exempt
@transaction.atomic
def upsert_account(request: HttpRequest) -> JsonResponse:
    """Create/update the lightweight Accounts row for the authenticated user.

    Expected JSON:
    - is_active: bool (optional; default false)
    """
    _require_auth(request)
    body = _require_json(request)

    is_active = body.get("is_active", False)
    if isinstance(is_active, str):
        is_active_norm = is_active.strip().lower()
        if is_active_norm in {"1", "true", "yes", "on"}:
            is_active = True
        elif is_active_norm in {"0", "false", "no", "off"}:
            is_active = False
        else:
            return _json_error("is_active must be boolean", status=400)

    is_active = bool(is_active)

    acc, created = Accounts.objects.get_or_create(account=request.user, defaults={"is_active": is_active})
    if not created and acc.is_active != is_active:
        acc.is_active = is_active
        acc.save(update_fields=["is_active"])

    return JsonResponse(
        {"ok": True, "account": _account_payload(acc), "created": created},
        status=201 if created else 200,
    )


@require_POST
@csrf_exempt
@transaction.atomic
def set_active(request: HttpRequest) -> JsonResponse:
    """Enable/disable the user's account linkage.

    Expected JSON:
    - is_active: bool (required)
    """
    _require_auth(request)
    body = _require_json(request)

    if "is_active" not in body:
        return _json_error("is_active is required", status=400)

    is_active = body.get("is_active")
    if isinstance(is_active, str):
        is_active_norm = is_active.strip().lower()
        if is_active_norm in {"1", "true", "yes", "on"}:
            is_active = True
        elif is_active_norm in {"0", "false", "no", "off"}:
            is_active = False
        else:
            return _json_error("is_active must be boolean", status=400)

    is_active = bool(is_active)

    acc, _created = Accounts.objects.get_or_create(account=request.user, defaults={"is_active": is_active})
    acc.is_active = is_active
    acc.save(update_fields=["is_active"])

    return JsonResponse({"ok": True, "account": _account_payload(acc)})


@require_GET
def status(request: HttpRequest) -> JsonResponse:
    """Compact status endpoint.

    Returns:
    - is_active: bool
    """
    _require_auth(request)

    acc = Accounts.objects.filter(account=request.user).first()
    return JsonResponse(
        {"ok": True, "is_active": bool(acc.is_active) if acc else False, "account_exists": bool(acc)}
    )
