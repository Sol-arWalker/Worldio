from __future__ import annotations



from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Prefetch
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .models import Conversation, EncryptedMessageKey, Message, UserDeviceKey

User = get_user_model()


def _json_error(message: str, *, status: int = 400, **extra) -> JsonResponse:
    payload = {"ok": False, "error": message}
    if extra:
        payload.update(extra)
    return JsonResponse(payload, status=status)


def _require_auth(request):
    if not request.user or not request.user.is_authenticated:
        raise PermissionDenied("Authentication required")


def _require_participant(request, conversation_id: int) -> Conversation:
    conv = (
        Conversation.objects.filter(id=conversation_id, participants=request.user)
        .distinct()
        .first()
    )
    if not conv:
        raise PermissionDenied("Not a conversation participant")
    return conv


@require_GET
def list_conversations(request):
    """List conversations for the authenticated user."""
    _require_auth(request)

    qs = (
        Conversation.objects.filter(participants=request.user)
        .distinct()
        .order_by("-created_at")
        .prefetch_related(
            Prefetch(
                "participants",
                queryset=User.objects.all().only("id", "username"),
            )
        )
    )

    data = []
    for conv in qs:
        participants = [
            {"id": u.id, "username": getattr(u, "username", str(u))}
            for u in conv.participants.all()
        ]
        data.append(
            {
                "id": conv.id,
                "is_group": conv.is_group,
                "created_at": conv.created_at,
                "participants": participants,
            }
        )

    return JsonResponse({"ok": True, "conversations": data})


@require_POST
@transaction.atomic
def get_or_create_conversation(request):
    """Create/get a 1:1 conversation.

    Expected JSON body:
    - other_user_id: int

    Returns:
    - conversation: {id, is_group, ...}
    """
    _require_auth(request)

    try:
        body = request.json
    except Exception:
        return _json_error("Invalid JSON body", status=400)

    other_user_id = body.get("other_user_id")
    if not other_user_id:
        return _json_error("other_user_id is required", status=400)

    try:
        other_user_id = int(other_user_id)
    except (TypeError, ValueError):
        return _json_error("other_user_id must be an integer", status=400)

    if other_user_id == request.user.id:
        return _json_error("Cannot create conversation with yourself", status=400)

    other = User.objects.filter(id=other_user_id).only("id").first()
    if not other:
        return _json_error("User not found", status=404)

    # Find existing 1:1 conversation.
    # For 1:1, we expect participants set == {request.user, other}
    # Use intersection strategy: filter conversations with both participants.
    conv = (
        Conversation.objects.filter(is_group=False)
        .filter(participants=request.user)
        .filter(participants=other)
        .distinct()
        .first()
    )

    if conv:
        return JsonResponse(
            {
                "ok": True,
                "conversation": {
                    "id": conv.id,
                    "is_group": conv.is_group,
                    "created_at": conv.created_at,
                },
                "created": False,
            }
        )

    conv = Conversation.objects.create(is_group=False)
    conv.participants.add(request.user, other)

    return JsonResponse(
        {
            "ok": True,
            "conversation": {
                "id": conv.id,
                "is_group": conv.is_group,
                "created_at": conv.created_at,
            },
            "created": True,
        }
    )


@require_GET
def list_messages(request, conversation_id: int):
    """Fetch paginated messages for a conversation.


    Query params:
    - limit (default 30, max 200)
    - cursor (optional: message id; returns messages with id < cursor)

    Returns messages with encrypted_key for the current user's active devices.
    """
    _require_auth(request)

    limit = request.GET.get("limit", "30")
    cursor = request.GET.get("cursor")

    try:
        limit_i = int(limit)
    except (TypeError, ValueError):
        return _json_error("limit must be an integer", status=400)

    if limit_i <= 0:
        return _json_error("limit must be > 0", status=400)
    if limit_i > 200:
        limit_i = 200

    try:
        cursor_i = int(cursor) if cursor is not None else None
    except (TypeError, ValueError):
        return _json_error("cursor must be an integer", status=400)

    conv = _require_participant(request, conversation_id)

    base = Message.objects.filter(conversation=conv).order_by("-id")
    if cursor_i is not None:
        base = base.filter(id__lt=cursor_i)

    # Load active recipient keys for current user's devices.
    devices_qs = UserDeviceKey.objects.filter(user=request.user, is_active=True)

    messages = base[: limit_i + 1]
    has_more = len(messages) > limit_i
    messages = messages[:limit_i]

    device_ids = list(devices_qs.values_list("id", flat=True))

    # Map: message_id -> list of {device_key_id, encrypted_key, device_id}
    keys_map = {}
    if device_ids and messages:
        keys = (
            EncryptedMessageKey.objects.filter(message__in=messages)
            .filter(recipient_device_id__in=device_ids)
            .select_related("recipient_device")
        )
        for k in keys:
            keys_map.setdefault(k.message_id, []).append(
                {
                    "device_key_id": k.recipient_device_id,
                    "device_id": k.recipient_device.device_id,
                    "encrypted_key": k.encrypted_key,
                }
            )

    msgs = []
    for m in messages:
        msgs.append(
            {
                "id": m.id,
                "sender_id": m.sender_id,
                "message_type": m.message_type,
                "ciphertext": m.ciphertext,
                "iv": m.iv,
                "created_at": m.created_at,
                "encrypted_keys": keys_map.get(m.id, []),
            }
        )

    next_cursor = msgs[-1]["id"] if msgs and not has_more else (msgs[-1]["id"] if msgs else None)

    return JsonResponse(
        {
            "ok": True,
            "conversation_id": conv.id,
            "messages": msgs,
            "page": {
                "limit": limit_i,
                "has_more": has_more,
                "next_cursor": next_cursor,
            },
        }
    )


@require_POST
@transaction.atomic
def send_encrypted_message(request):
    """Store encrypted message + per-recipient encrypted keys.

    Expected JSON body:
    - conversation_id: int
    - message_type: "text"|"image"|"file" (optional default "text")
    - ciphertext: str (required)
    - iv: str (optional)
    - recipient_device_keys: list of { device_key_id: int, encrypted_key: str }

    Rules:
    - request.user must be a participant of the conversation
    - recipient devices must belong to conversation participants (excluding sender)
    - create Message and EncryptedMessageKey rows atomically
    """
    _require_auth(request)

    try:
        body = request.json
    except Exception:
        return _json_error("Invalid JSON body", status=400)

    conversation_id = body.get("conversation_id")
    if not conversation_id:
        return _json_error("conversation_id is required", status=400)

    try:
        conversation_id = int(conversation_id)
    except (TypeError, ValueError):
        return _json_error("conversation_id must be an integer", status=400)

    conv = _require_participant(request, conversation_id)

    message_type = body.get("message_type", "text")
    if message_type not in {"text", "image", "file"}:
        return _json_error("Invalid message_type", status=400)

    ciphertext = body.get("ciphertext")
    if ciphertext is None or ciphertext == "":
        return _json_error("ciphertext is required", status=400)

    iv = body.get("iv", "")

    recipient_device_keys = body.get("recipient_device_keys")
    if not isinstance(recipient_device_keys, list) or not recipient_device_keys:
        return _json_error("recipient_device_keys must be a non-empty list", status=400)

    cleaned: list[dict] = []
    for item in recipient_device_keys:
        if not isinstance(item, dict):
            return _json_error("Each recipient_device_keys item must be an object", status=400)
        dk_id = item.get("device_key_id")
        ek = item.get("encrypted_key")
        if dk_id is None or ek is None or ek == "":
            return _json_error("device_key_id and encrypted_key are required", status=400)
        try:
            dk_id = int(dk_id)
        except (TypeError, ValueError):
            return _json_error("device_key_id must be an integer", status=400)
        if not isinstance(ek, str):
            return _json_error("encrypted_key must be a string", status=400)
        cleaned.append({"device_key_id": dk_id, "encrypted_key": ek})

    # Validate recipient device keys
    # - belong to a conversation participant
    # - are active
    # - not belonging to sender
    participant_ids = set(conv.participants.values_list("id", flat=True))
    if request.user.id not in participant_ids:
        raise PermissionDenied("Not a conversation participant")

    cleaned_device_ids = [x["device_key_id"] for x in cleaned]

    allowed_device_keys = list(
        UserDeviceKey.objects.filter(id__in=cleaned_device_ids, is_active=True)
        .select_related("user")
    )

    allowed_by_id = {d.id: d for d in allowed_device_keys}
    missing = sorted(set(cleaned_device_ids) - set(allowed_by_id.keys()))
    if missing:
        return _json_error("One or more device_key_id are invalid/inactive", status=400, missing=missing)

    # Ensure all belong to participants (and not sender)
    for dk in allowed_by_id.values():
        if dk.user_id not in participant_ids:
            return _json_error("Recipient device does not belong to conversation participant", status=403)
        if dk.user_id == request.user.id:
            return _json_error("Cannot send encrypted key to sender device(s)", status=403)

    # Create message + keys
    msg = Message.objects.create(
        conversation=conv,
        sender=request.user,
        ciphertext=ciphertext,
        iv=iv or "",
        message_type=message_type,
    )

    EncryptedMessageKey.objects.bulk_create(
        [
            EncryptedMessageKey(
                message=msg,
                recipient_device=allowed_by_id[x["device_key_id"]],
                encrypted_key=x["encrypted_key"],
            )
            for x in cleaned
        ]
    )

    return JsonResponse(
        {
            "ok": True,
            "message": {
                "id": msg.id,
                "conversation_id": conv.id,
                "sender_id": msg.sender_id,
                "message_type": msg.message_type,
                "created_at": msg.created_at,
            },
        },
        status=201,
    )


@require_GET
def active_device_keys(request, user_id: int):
    """Return active device public keys for a given user (participants only).

    Query rules: caller must be participant of at least one conversation with user_id.

    Returns:
    - list of {device_key_id, device_id, public_key}
    """
    _require_auth(request)

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return _json_error("user_id must be an integer", status=400)

    # Caller can only fetch keys for conversation participants.
    allowed = Conversation.objects.filter(is_group=False).filter(participants=request.user).filter(
        participants_id=user_id
    )
    if not allowed.exists():
        # If you support groups later, broaden this check.
        raise PermissionDenied("Not allowed to view device keys for this user")

    devices = UserDeviceKey.objects.filter(user_id=user_id, is_active=True).only(
        "id", "device_id", "public_key", "created_at"
    )

    return JsonResponse(
        {
            "ok": True,
            "user_id": user_id,
            "device_keys": [
                {
                    "device_key_id": d.id,
                    "device_id": d.device_id,
                    "public_key": d.public_key,
                    "created_at": d.created_at,
                }
                for d in devices
            ],
        }
    )


# ---- Compatibility: request.json for plain Django ----
# Django doesn't provide request.json by default.
# Many setups add it; if not, we add a small shim.

from django.http import HttpRequest  # noqa: E402


def _get_request_json(self: HttpRequest):
    import json

    if hasattr(self, "_cached_json"):
        return self._cached_json
    try:
        raw = self.body.decode("utf-8")
        self._cached_json = json.loads(raw) if raw else {}
    except Exception as e:
        raise e
    return self._cached_json


if not hasattr(HttpRequest, "json"):
    HttpRequest.json = property(_get_request_json)

