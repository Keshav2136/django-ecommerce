"""Postgres/Supabase config + optional auth tests.

No Postgres server needed: DATABASE_URL parsing is unit-tested and
the auth gate is exercised with override_settings against the
default SQLite test database.
"""
import base64
import hashlib
import hmac
import json
import time

from django.test import SimpleTestCase, TestCase, override_settings

from config.auth import verify_jwt
from config.settings import parse_database_url


def mint_jwt(secret, payload):
    def b64(raw):
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps(payload).encode())
    sig = hmac.new(secret.encode(), f"{header}.{body}".encode(),
                   hashlib.sha256).digest()
    return f"{header}.{body}.{b64(sig)}"


class DatabaseUrlTests(SimpleTestCase):
    def test_supabase_pooler_url(self):
        config = parse_database_url(
            "postgresql://postgres.myref:s3cret@"
            "aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
            "?sslmode=require"
        )
        self.assertEqual(
            config["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(config["NAME"], "postgres")
        self.assertEqual(config["USER"], "postgres.myref")
        self.assertEqual(config["PORT"], 6543)
        self.assertEqual(config["OPTIONS"], {"sslmode": "require"})
        # Transaction pooler: no server-side cursors/persistent conns.
        self.assertTrue(config["DISABLE_SERVER_SIDE_CURSORS"])
        self.assertEqual(config["CONN_MAX_AGE"], 0)

    def test_direct_postgres_url(self):
        config = parse_database_url(
            "postgresql://app:pw@localhost:5436/shop")
        self.assertEqual(config["NAME"], "shop")
        self.assertFalse(config["DISABLE_SERVER_SIDE_CURSORS"])
        self.assertEqual(config["CONN_MAX_AGE"], 60)

    def test_sqlite_urls(self):
        self.assertEqual(
            parse_database_url("sqlite:///rel.db")["NAME"], "rel.db")
        self.assertEqual(
            parse_database_url("sqlite:////abs/x.db")["NAME"], "/abs/x.db")

    def test_unsupported_scheme_rejected(self):
        with self.assertRaises(ValueError):
            parse_database_url("mysql://u:p@host/db")


class OptionalAuthTests(TestCase):
    def test_disabled_by_default(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/healthz").status_code, 200)

    @override_settings(API_KEY="test-key-123")
    def test_api_key_gate(self):
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 401)
        self.assertEqual(
            self.client.get("/", HTTP_X_API_KEY="wrong").status_code, 401)
        self.assertEqual(
            self.client.get(
                "/", HTTP_X_API_KEY="test-key-123").status_code, 200)
        self.assertEqual(
            self.client.get(
                "/", HTTP_AUTHORIZATION="Bearer test-key-123"
            ).status_code, 200)
        # Browser login form sets a cookie that lets the storefront in.
        login = self.client.post("/auth/login", {"token": "test-key-123"})
        self.assertEqual(login.status_code, 303)
        self.assertEqual(self.client.get("/").status_code, 200)

    @override_settings(JWT_SECRET="test-jwt-secret",
                       JWT_AUDIENCE="authenticated")
    def test_jwt_gate(self):
        good = mint_jwt("test-jwt-secret",
                        {"sub": "u1", "aud": "authenticated",
                         "exp": int(time.time()) + 3600})
        expired = mint_jwt("test-jwt-secret",
                           {"aud": "authenticated",
                            "exp": int(time.time()) - 10})
        self.assertEqual(self.client.get("/").status_code, 401)
        self.assertEqual(
            self.client.get(
                "/", HTTP_AUTHORIZATION=f"Bearer {good}").status_code, 200)
        self.assertEqual(
            self.client.get(
                "/", HTTP_AUTHORIZATION=f"Bearer {expired}").status_code,
            401)

    def test_verify_jwt_rejects_tampering(self):
        token = mint_jwt("s3cret", {"exp": int(time.time()) + 60})
        self.assertIsNotNone(verify_jwt(token, "s3cret"))
        self.assertIsNone(verify_jwt(token, "other-secret"))
        self.assertIsNone(verify_jwt(token + "x", "s3cret"))
        self.assertIsNone(verify_jwt("not-a-jwt", "s3cret"))
