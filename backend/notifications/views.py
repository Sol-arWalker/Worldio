from __future__ import annotations

import json

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import JsonResponse, HttpRequest
from django.views.decorators.http import require_GET, require_POST

from .models import Notification

User = get_user_model()


def _json_error(message: str, *, status: int = 400, **extra) -> JsonResponse:
    payload = {"ok": False, "error": message}
    if extra:
        payload.update(extra)
    return JsonResponse(payload, status=status)


def _require_auth(request: HttpRequest):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        raise PermissionDenied("Authentication required")


def _request_json(request: HttpRequest) -> dict:
    if hasattr(request, "json"):
        return request.json  # type: ignore[attr-defined]

    # Plain Django shim
    try:
        raw = request.body.decode("utf-8")
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


@require_GET
def list_notifications(request, limit: int = 50):
    """List notifications for the authenticated user.

    Query params:
    - limit (default 50, max 200)
    - unread_only (optional: true/1)
    """
    _require_auth(request)

    limit_s = request.GET.get("limit", str(limit))
    unread_only = request.GET.get("unread_only", "false").lower() in {"1", "true", "yes", "y"}

    try:
        limit_i = int(limit_s)
    except (TypeError, ValueError):
        return _json_error("limit must be an integer", status=400)

    if limit_i <= 0:
        return _json_error("limit must be > 0", status=400)
    if limit_i > 200:
        limit_i = 200

    qs = Notification.objects.filter(user=request.user).order_by("-created_at")
    if unread_only:
        qs = qs.filter(is_read=False)

    items = qs.select_related().only(
        "id",
        "notification_type",
        "title",
        "message",
        "is_read",
        "created_at",
    )[:limit_i]

    return JsonResponse(
        {
            "ok": True,
            "notifications": [
                {
                    "id": n.id,
                    "notification_type": n.notification_type,
                    "title": n.title,
                    "message": n.message,
                    "is_read": n.is_read,
                    "created_at": n.created_at,
                }
                for n in items
            ],
            "meta": {
                "limit": limit_i,
                "unread_only": unread_only,
                "unread_count": Notification.objects.filter(user=request.user, is_read=False).count(),
            },
        }
    )


@require_POST
@transaction.atomic
def mark_read(request):
    """Mark notifications as read.

    JSON body:
    - ids: optional list[int]
      - if omitted: mark all for user

    Returns:
    - updated_count
    """
    _require_auth(request)

    body = _request_json(request)

    ids = body.get("ids")
    if ids is None:
        # mark all
        updated = Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return JsonResponse({"ok": True, "updated_count": updated})

    if not isinstance(ids, list) or not ids:
        return _json_error("ids must be a non-empty list", status=400)

    cleaned_ids: list[int] = []
    for x in ids:
        try:
            cleaned_ids.append(int(x))
        except (TypeError, ValueError):
            return _json_error("All ids must be integers", status=400)

    updated = (
        Notification.objects.filter(user=request.user, id__in=cleaned_ids, is_read=False)
        .update(is_read=True)
    )

    return JsonResponse({"ok": True, "updated_count": updated})


@require_POST
@transaction.atomic
def create_notification(request):
    """Create a notification.

    This is typically called by server-side events.

    JSON body:
    - user_id: int (required)
    - notification_type: str
    - title: str
    - message: str

    Notes:
    - No authentication/permission model beyond requiring login, because
      the project currently has no explicit service layer.
    - In real deployment, protect this endpoint (admin/service only).
    """
    _require_auth(request)

    body = _request_json(request)

    user_id = body.get("user_id")
    notif_type = body.get("notification_type")
    title = body.get("title")
    message = body.get("message")

    if user_id is None:
        return _json_error("user_id is required", status=400)
    if notif_type is None:
        return _json_error("notification_type is required", status=400)
    if not title:
        return _json_error("title is required", status=400)
    if message is None or message == "":
        return _json_error("message is required", status=400)

    try:
        user_id_i = int(user_id)
    except (TypeError, ValueError):
        return _json_error("user_id must be an integer", status=400)

    allowed_types = {t[0] for t in Notification.NOTIFICATION_TYPES}
    if notif_type not in allowed_types:
        return _json_error("Invalid notification_type", status=400, allowed_types=sorted(allowed_types))

    target_user = User.objects.filter(id=user_id_i).only("id").first()
    if not target_user:
        return _json_error("User not found", status=404)

    n = Notification.objects.create(
        user=target_user,
        notification_type=notif_type,
        title=title,
        message=message,
    )

    return JsonResponse(
        {
            "ok": True,
            "notification": {
                "id": n.id,
                "notification_type": n.notification_type,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "created_at": n.created_at,
            },
        },
        status=201,
    )


# Compatibility shim: provide request.json when missing.
if not hasattr(HttpRequest, "json"):

    def _get_request_json(self: HttpRequest):
        try:
            raw = self.body.decode("utf-8")
            return json.loads(raw) if raw else {}
        except Exception:
            return {}

    HttpRequest.json = property(_get_request_json)  # type: ignore[attr-defined]

