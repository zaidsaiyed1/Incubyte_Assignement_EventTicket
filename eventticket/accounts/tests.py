import json

from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class AccountsApiTestMixin:
    """JSON request and JWT authentication helpers for accounts tests."""

    def post_json(self, path, payload, headers=None):
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            headers=headers or {},
        )

    def auth_headers_for(self, username, password):
        response = self.post_json(
            "/api/auth/login",
            {"username": username, "password": password},
        )
        self.assertEqual(
            response.status_code,
            200,
            "Expected /api/auth/login to return 200 with a JWT token.",
        )
        data = response.json()
        token = data.get("access") or data.get("token")
        self.assertTrue(token, "Login response must include an auth token.")
        return {"Authorization": f"Bearer {token}"}


class AuthApiTests(AccountsApiTestMixin, TestCase):
    """Tests for user registration, JWT login, refresh, and profile endpoints."""

    def test_auth_user_model_lives_in_accounts_app_not_core(self):
        from accounts.models import User as AccountsUser
        from core import models as core_models

        self.assertIs(User, AccountsUser)
        self.assertFalse(hasattr(core_models, "User"))

    def test_create_superuser_assigns_admin_role(self):
        superuser = User.objects.create_superuser(
            username="root_admin", password="StrongPassword123!"
        )
        self.assertEqual(superuser.role, "admin")
        self.assertTrue(superuser.is_staff)
        self.assertTrue(superuser.is_superuser)

    def test_soft_deleted_user_save_syncs_is_active_false(self):
        user = User.objects.create_user(
            username="sync_user", password="StrongPassword123!"
        )
        user.is_deleted = True
        user.save(update_fields=["is_deleted"])

        user.refresh_from_db()
        self.assertFalse(user.is_active)

    def test_register_defaults_role_to_user_and_returns_user_and_tokens(self):
        response = self.post_json(
            "/api/auth/register",
            {
                "username": "alice",
                "email": "alice@example.com",
                "password": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["user"]["username"], "alice")
        self.assertEqual(data["user"]["email"], "alice@example.com")
        self.assertEqual(data["user"]["role"], "user")
        self.assertTrue(data.get("access"))
        self.assertTrue(data.get("refresh"))

        created = User.objects.get(username="alice")
        self.assertTrue(created.check_password("StrongPassword123!"))
        self.assertFalse(created.is_deleted)

    def test_register_allows_explicit_admin_role(self):
        response = self.post_json(
            "/api/auth/register",
            {
                "username": "new_admin",
                "password": "AdminPassword123!",
                "role": "admin",
            },
        )

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["user"]["role"], "admin")
        self.assertEqual(User.objects.get(username="new_admin").role, "admin")

    def test_register_rejects_invalid_role_with_400(self):
        response = self.post_json(
            "/api/auth/register",
            {
                "username": "bad_role_user",
                "password": "StrongPassword123!",
                "role": "superhacker",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_register_rejects_password_shorter_than_8_chars_with_400(self):
        response = self.post_json(
            "/api/auth/register",
            {
                "username": "short_pw_user",
                "password": "short12",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_register_accepts_simple_8_char_password(self):
        response = self.post_json(
            "/api/auth/register",
            {
                "username": "simple_pw_user",
                "password": "test1234",
            },
        )

        self.assertEqual(response.status_code, 201)

    def test_register_rejects_duplicate_username_with_400(self):
        User.objects.create_user(username="alice", password="StrongPassword123!")

        response = self.post_json(
            "/api/auth/register",
            {
                "username": "alice",
                "email": "alice2@example.com",
                "password": "StrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_login_returns_tokens_and_user_profile_for_valid_credentials(self):
        from rest_framework_simplejwt.tokens import AccessToken

        User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="StrongPassword123!",
            role="admin",
        )

        response = self.post_json(
            "/api/auth/login",
            {"username": "bob", "password": "StrongPassword123!"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("access"))
        self.assertTrue(data.get("refresh"))
        self.assertEqual(data["user"]["username"], "bob")
        self.assertEqual(data["user"]["email"], "bob@example.com")
        self.assertEqual(data["user"]["role"], "admin")

        decoded = AccessToken(data["access"])
        self.assertEqual(decoded["username"], "bob")
        self.assertEqual(decoded["role"], "admin")

    def test_login_rejects_invalid_credentials_with_401(self):
        User.objects.create_user(username="bob", password="StrongPassword123!")

        response = self.post_json(
            "/api/auth/login",
            {"username": "bob", "password": "WrongPassword!"},
        )

        self.assertEqual(response.status_code, 401)

    def test_login_rejects_soft_deleted_user_with_401(self):
        User.objects.create_user(
            username="deleted_user",
            password="StrongPassword123!",
            is_deleted=True,
        )

        response = self.post_json(
            "/api/auth/login",
            {"username": "deleted_user", "password": "StrongPassword123!"},
        )

        self.assertEqual(response.status_code, 401)

    def test_refresh_returns_new_access_token(self):
        User.objects.create_user(username="carol", password="StrongPassword123!")
        login_resp = self.post_json(
            "/api/auth/login",
            {"username": "carol", "password": "StrongPassword123!"},
        )
        self.assertEqual(login_resp.status_code, 200)

        refresh_resp = self.post_json(
            "/api/auth/refresh",
            {"refresh": login_resp.json()["refresh"]},
        )

        self.assertEqual(refresh_resp.status_code, 200)
        self.assertTrue(refresh_resp.json().get("access"))

    def test_refresh_rejects_soft_deleted_user_with_401(self):
        user = User.objects.create_user(
            username="carol_del", password="StrongPassword123!"
        )
        login_resp = self.post_json(
            "/api/auth/login",
            {"username": "carol_del", "password": "StrongPassword123!"},
        )
        self.assertEqual(login_resp.status_code, 200)

        user.is_deleted = True
        user.save(update_fields=["is_deleted"])

        refresh_resp = self.post_json(
            "/api/auth/refresh",
            {"refresh": login_resp.json()["refresh"]},
        )

        self.assertEqual(refresh_resp.status_code, 401)

    def test_me_returns_authenticated_user_profile(self):
        User.objects.create_user(
            username="dave",
            email="dave@example.com",
            password="StrongPassword123!",
        )
        headers = self.auth_headers_for("dave", "StrongPassword123!")

        response = self.client.get("/api/auth/me", headers=headers)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["username"], "dave")
        self.assertEqual(data["email"], "dave@example.com")
        self.assertEqual(data["role"], "user")

    def test_me_rejects_unauthenticated_and_soft_deleted_user_with_401(self):
        anon_resp = self.client.get("/api/auth/me")
        self.assertEqual(anon_resp.status_code, 401)

        user = User.objects.create_user(
            username="eve_del", password="StrongPassword123!"
        )
        headers = self.auth_headers_for("eve_del", "StrongPassword123!")

        user.is_deleted = True
        user.save(update_fields=["is_deleted"])

        deleted_resp = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(deleted_resp.status_code, 401)
