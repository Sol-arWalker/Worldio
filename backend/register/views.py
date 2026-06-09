from __future__ import annotations

import json
from typing import Any

from django.contrib.auth import authenticate, get_user_model, login as auth_login, logout as auth_logout
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse, HttpRequest
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt

User = get_user_model()


def _json_error(message: str, *, status: int = 400, **extra) -> JsonResponse:
    payload: dict[str, Any] = {"ok": False, "error": message}
    if extra:
        payload.update(extra)
    return JsonResponse(payload, status=status)


def _require_json(request: HttpRequest) -> dict[str, Any]:
    if hasattr(request, "json"):
        return request.json  # type: ignore[attr-defined]
    try:
        raw = request.body.decode("utf-8")
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


def _get_request_json_shim() -> None:
    # Optional compatibility for setups where request.json is not available.
    if not hasattr(HttpRequest, "json"):

        def _get_request_json(self: HttpRequest):
            try:
                raw = self.body.decode("utf-8")
                return json.loads(raw) if raw else {}
            except Exception:
                return {}

        HttpRequest.json = property(_get_request_json)  # type: ignore[attr-defined]


_get_request_json_shim()


@require_POST
@csrf_exempt
@transaction.atomic
def signup(request: HttpRequest) -> JsonResponse:
    """Create a new user account.

    Expected JSON body:
    - username (string, required)
    - email (string, required)
    - password (string, required)
    - profile_picture (optional: not supported via this endpoint unless you add multipart upload)

    Notes:
    - Uses Django session authentication via `auth.login()`.
    - Returns {ok, user:{id, username, email}}.
    """

    body = _require_json(request)

    username = body.get("username")
    email = body.get("email")
    password = body.get("password")

    if not username:
        return _json_error("username is required", status=400)
    if not email:
        return _json_error("email is required", status=400)
    if not password:
        return _json_error("password is required", status=400)

    username = str(username).strip()
    email = str(email).strip().lower()

    if not username:
        return _json_error("username cannot be blank", status=400)

    if len(username) > 150:
        return _json_error("username too long", status=400)

    # Basic password sanity; Django will enforce stronger validators if configured.
    if len(str(password)) < 8:
        return _json_error("password must be at least 8 characters", status=400)

    try:
        with transaction.atomic():
            user = User.objects.create_user(username=username, email=email, password=password)
            # Auto-login after signup
            auth_login(request, user)
    except IntegrityError:
        # Likely duplicate username/email
        return _json_error("username/email already exists", status=409)
    except ValidationError as e:
        return _json_error("invalid signup data", status=400, details=str(e))

    return JsonResponse(
        {
            "ok": True,
            "user": {
                "id": user.id,
                "username": getattr(user, "username", None),
                "email": getattr(user, "email", None),
            },
        },
        status=201,
    )


@require_POST
@csrf_exempt
def login(request: HttpRequest) -> JsonResponse:
    """Authenticate user and start a session.

    Expected JSON body:
    - username or email (either is accepted)
    - password

    Returns:
    - ok + user
    """

    body = _require_json(request)

    password = body.get("password")
    username = body.get("username")
    email = body.get("email")

    if not password:
        return _json_error("password is required", status=400)

    identifier = None
    if username:
        identifier = str(username).strip()
    elif email:
        identifier = str(email).strip().lower()

    if not identifier:
        return _json_error("username or email is required", status=400)

    # Try authenticate by username field.
    # If identifier looks like an email, we can try by email->username mapping.
    user = None
    auth_user = authenticate(request, username=identifier, password=password)
    if auth_user is not None:
        user = auth_user
    else:
        # Fallback: if email provided, attempt to find matching username/email
        if "@" in identifier and hasattr(User, "objects"):
            candidate = User.objects.filter(email__iexact=identifier).only("id", "username", "email")
            u = candidate.first()
            if u:
                user = authenticate(request, username=u.username, password=password)

    if user is None:
        return _json_error("Invalid credentials", status=401)

    auth_login(request, user)

    return JsonResponse(
        {
            "ok": True,
            "user": {
                "id": user.id,
                "username": getattr(user, "username", None),
                "email": getattr(user, "email", None),
            },
        }
    )


@require_POST
@csrf_exempt
def logout(request: HttpRequest) -> JsonResponse:
    """Logout current user (session)."""

    auth_logout(request)
    return JsonResponse({"ok": True})


@require_GET
def login_view(request: HttpRequest) -> JsonResponse:
    """Compatibility endpoint so a GET on login returns JSON for frontends."""
    return JsonResponse({"ok": False, "error": "Use POST with JSON {username/email, password}"}, status=405)




@require_GET
def me(request: HttpRequest) -> JsonResponse:
    """Return the currently authenticated user (session-based)."""

    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return _json_error("Authentication required", status=401)

    return JsonResponse(
        {
            "ok": True,
            "user": {
                "id": user.id,
                "username": getattr(user, "username", None),
                "email": getattr(user, "email", None),
                "profile_picture": getattr(getattr(user, "profile_picture", None), "url", None)
                if getattr(user, "profile_picture", None)
                else None,
            },
        }
    )

