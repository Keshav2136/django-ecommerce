"""Optional API-key / JWT auth, disabled by default.

Django's own auth still guards ``/admin/``. This middleware is an
extra shared-key gate for the storefront, enforced only when one of
these env vars (read into settings) is set:

- ``API_KEY``: clients send ``X-API-Key: <key>`` or
  ``Authorization: Bearer <key>``; browsers can paste it into the
  login form at ``/auth/login`` (sets an HttpOnly cookie).
- ``JWT_SECRET``: HS256 signing secret; ``Authorization: Bearer
  <jwt>`` is verified (signature, ``exp``, ``nbf``) with the stdlib
  only. Optionally pin ``JWT_AUDIENCE`` / ``JWT_ISSUER``. This accepts
  tokens from any HS256 issuer -- e.g. Supabase Auth with its legacy
  JWT secret (audience ``authenticated``). Asymmetric tokens
  (RS256/ES256) are not accepted.

With neither set the middleware is a no-op, so local dev and the test
suite run open exactly as before. ``/healthz``, ``/admin/`` and
``/static/`` are always exempt. This is a starter-grade gate, not
customer accounts. Never commit a real key/secret.
"""
import base64
import hashlib
import hmac
import json
import time
from urllib.parse import quote, unquote

from django.conf import settings
from django.http import HttpResponse, JsonResponse

COOKIE_NAME = "auth_token"
_EXEMPT_PREFIXES = ("/healthz", "/admin/", "/static/")


def _setting(name):
    return getattr(settings, name, "") or ""


def auth_enabled():
    return bool(_setting("API_KEY") or _setting("JWT_SECRET"))


def _b64decode(segment):
    return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))


def verify_jwt(token, secret, audience=None, issuer=None, now=None):
    """Return the payload dict for a valid HS256 JWT, else None."""
    if not token or not secret:
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    header_b64, payload_b64, signature_b64 = parts
    try:
        header = json.loads(_b64decode(header_b64))
        payload = json.loads(_b64decode(payload_b64))
        signature = _b64decode(signature_b64)
    except Exception:
        return None
    if not isinstance(header, dict) or header.get("alg") != "HS256":
        return None
    if not isinstance(payload, dict):
        return None
    expected = hmac.new(
        secret.encode(), f"{header_b64}.{payload_b64}".encode(),
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(expected, signature):
        return None
    now = int(time.time()) if now is None else now
    if payload.get("exp") is not None and now >= int(payload["exp"]):
        return None
    if payload.get("nbf") is not None and now < int(payload["nbf"]):
        return None
    if audience:
        aud = payload.get("aud")
        audiences = aud if isinstance(aud, list) else [aud]
        if audience not in audiences:
            return None
    if issuer and payload.get("iss") != issuer:
        return None
    return payload


def token_is_valid(token):
    """True if token is the API key or a JWT valid under JWT_SECRET."""
    if not token:
        return False
    api_key = _setting("API_KEY")
    if api_key and hmac.compare_digest(token, api_key):
        return True
    return verify_jwt(
        token, _setting("JWT_SECRET"),
        audience=_setting("JWT_AUDIENCE") or None,
        issuer=_setting("JWT_ISSUER") or None,
    ) is not None


def _candidate_tokens(request):
    tokens = []
    if request.headers.get("X-API-Key"):
        tokens.append(request.headers["X-API-Key"].strip())
    authorization = request.headers.get("Authorization", "")
    if authorization.lower().startswith("bearer "):
        tokens.append(authorization[7:].strip())
    if request.COOKIES.get(COOKIE_NAME):
        tokens.append(unquote(request.COOKIES[COOKIE_NAME]))
    return tokens


def _login_page(error=""):
    message = f'<p style="color:#a11">{error}</p>' if error else ""
    return (
        "<!doctype html><html><head><meta charset=utf-8>"
        "<title>Login</title></head>"
        '<body style="font-family:system-ui,sans-serif;margin:3rem auto;'
        'max-width:22rem;padding:0 1rem"><h1>Login</h1>'
        f"{message}"
        '<form method="post" action="/auth/login">'
        '<label>API key or JWT<br>'
        '<input type="password" name="token" required '
        'style="width:100%;padding:.5rem"></label>'
        '<p><button type="submit" style="padding:.5rem 1rem">'
        "Log in</button></p></form></body></html>"
    )


class OptionalAuthMiddleware:
    """No-op unless API_KEY or JWT_SECRET is set in the environment."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not auth_enabled() or request.path.startswith(_EXEMPT_PREFIXES):
            return self.get_response(request)

        if request.path == "/auth/login":
            if request.method == "POST":
                token = (request.POST.get("token") or "").strip()
                if token_is_valid(token):
                    response = HttpResponse(status=303)
                    response["Location"] = "/"
                    response.set_cookie(
                        COOKIE_NAME, quote(token, safe="-._~"),
                        max_age=43200, httponly=True, samesite="Lax",
                        secure=request.is_secure(),
                    )
                    return response
                return HttpResponse(
                    _login_page("Invalid API key or JWT."), status=401)
            return HttpResponse(_login_page())

        if any(token_is_valid(t) for t in _candidate_tokens(request)):
            return self.get_response(request)

        if "application/json" in request.headers.get("Accept", ""):
            response = JsonResponse(
                {"detail": "unauthorized: send X-API-Key or "
                           "Authorization: Bearer <api-key-or-jwt>"},
                status=401)
            response["WWW-Authenticate"] = "Bearer"
            return response
        return HttpResponse(_login_page(), status=401)
