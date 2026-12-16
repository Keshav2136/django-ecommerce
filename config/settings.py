"""Django settings for the e-commerce starter.

Local development defaults only: SQLite, no API-key/JWT gate. Set
DATABASE_URL to a postgresql:// URL (e.g. a Supabase pooler string)
for Postgres, and API_KEY and/or JWT_SECRET to enable the optional
auth gate in config.auth. Before any real deployment also set a real
DJANGO_SECRET_KEY, DJANGO_DEBUG=0, and DJANGO_ALLOWED_HOSTS.
"""
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-change-me")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if host.strip()
]

# `manage.py test` always runs on SQLite with the auth gate off, even
# if the shell has DATABASE_URL/API_KEY exported (e.g. pointing at
# Supabase): tests must never touch that database. Auth/URL parsing
# are covered by unit tests using override_settings.
_RUNNING_TESTS = len(sys.argv) > 1 and sys.argv[1] == "test"

# Optional API-key / JWT gate (config.auth); empty = disabled.
API_KEY = "" if _RUNNING_TESTS else os.environ.get("API_KEY", "")
JWT_SECRET = "" if _RUNNING_TESTS else os.environ.get("JWT_SECRET", "")
JWT_AUDIENCE = os.environ.get("JWT_AUDIENCE", "")
JWT_ISSUER = os.environ.get("JWT_ISSUER", "")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "shop",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # No-op unless API_KEY/JWT_SECRET is set; placed before CSRF so
    # its /auth/login form can set the auth cookie.
    "config.auth.OptionalAuthMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "shop.context_processors.cart_count",
            ],
        },
    },
]


def parse_database_url(url):
    """Build a Django DATABASES entry from a DATABASE_URL.

    Supports postgresql:// / postgres:// (Postgres, incl. Supabase --
    paste the pooler connection string, see README) and
    sqlite:///path. No dj-database-url dependency. Pooler endpoints
    (PgBouncer transaction mode, e.g. Supabase port 6543) get
    server-side cursors disabled and no persistent connections, as
    Django requires behind a transaction pooler.
    """
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme in ("postgres", "postgresql"):
        query = parse_qs(parsed.query)
        options = {}
        if "sslmode" in query:
            options["sslmode"] = query["sslmode"][0]
        # ?host=/path/to/socket supports Unix-socket Postgres URLs.
        host = query.get("host", [parsed.hostname or ""])[0]
        is_pooler = parsed.port == 6543 or "pooler" in host
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": unquote(parsed.path.lstrip("/")) or "postgres",
            "USER": unquote(parsed.username or ""),
            "PASSWORD": unquote(parsed.password or ""),
            "HOST": host,
            "PORT": parsed.port or 5432,
            "OPTIONS": options,
            "CONN_MAX_AGE": 0 if is_pooler else 60,
            "DISABLE_SERVER_SIDE_CURSORS": is_pooler,
        }
    if scheme == "sqlite":
        if url.startswith("sqlite:////"):
            name = "/" + url[len("sqlite:////"):]
        elif url.startswith("sqlite:///"):
            name = url[len("sqlite:///"):]
        elif url.startswith("sqlite://"):
            name = url[len("sqlite://"):]
        else:  # sqlite:relative.db
            name = url[len("sqlite:"):]
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": unquote(name) or ":memory:",
        }
    raise ValueError(
        f"Unsupported DATABASE_URL scheme {scheme!r}: "
        "use postgresql://... (Postgres/Supabase) or sqlite:///path.db"
    )


# SQLite by default so dev/tests need no Postgres server; DATABASE_URL
# (Postgres/Supabase) takes over when set.
_database_url = "" if _RUNNING_TESTS else \
    os.environ.get("DATABASE_URL", "").strip()
DATABASES = {
    "default": parse_database_url(_database_url) if _database_url else {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
