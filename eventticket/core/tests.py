import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import resolve, reverse
from django.utils import timezone

from core import views

User = get_user_model()


class HomeUrlTests(SimpleTestCase):
    """Verify URL resolution and reversal for the home route."""

    def test_root_url_resolves_to_home_view_name(self):
        match = resolve("/")
        self.assertEqual(match.view_name, "home")

    def test_home_url_reverses_to_root_path(self):
        self.assertEqual(reverse("home"), "/")


class HomeViewUnitTests(SimpleTestCase):
    """Unit tests for core.views.home using RequestFactory."""

    def setUp(self):
        self.factory = RequestFactory()

    def test_home_view_returns_welcome_message_for_get_request(self):
        request = self.factory.get("/")

        response = views.home(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Hello, welcome to the Event Ticketing System!",
            response.content.decode(response.charset),
        )

    def test_home_view_rejects_post_request_with_405(self):
        request = self.factory.post("/")

        response = views.home(request)

        self.assertEqual(response.status_code, 405)


class HomeEndpointTests(SimpleTestCase):
    """Integration tests for the home endpoint across HTTP methods and inputs."""

    def test_get_home_returns_200_and_welcome_message(self):
        response = self.client.get(reverse("home"))

        self.assertContains(
            response,
            "Hello, welcome to the Event Ticketing System!",
            status_code=200,
        )

    def test_get_home_ignores_unexpected_query_parameters(self):
        response = self.client.get(f"{reverse('home')}?filter=unused&page=99")

        self.assertContains(
            response,
            "Hello, welcome to the Event Ticketing System!",
            status_code=200,
        )

    def test_head_home_returns_200_with_empty_body(self):
        response = self.client.head(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"")

    def test_disallowed_http_methods_return_405_with_allow_header(self):
        url = reverse("home")
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url)

                self.assertEqual(response.status_code, 405)
                allow_methods = {
                    item.strip() for item in response["Allow"].split(",")
                }
                self.assertEqual(allow_methods, {"GET", "HEAD"})


class ProjectRoutingSmokeTests(SimpleTestCase):
    """Smoke checks for top-level URL routing in eventticket/urls.py."""

    def test_admin_route_redirects_anonymous_user_to_admin_login(self):
        response = self.client.get("/admin/")
        expected_target = f"{reverse('admin:login')}?next=/admin/"

        self.assertRedirects(
            response,
            expected_target,
            status_code=302,
            fetch_redirect_response=False,
        )

    def test_unknown_route_returns_404(self):
        response = self.client.get("/non-existent-endpoint/")

        self.assertEqual(response.status_code, 404)


# ---------------------------------------------------------------------------
# RED phase tests: assessment requirements yet to be implemented
# ---------------------------------------------------------------------------


class ApiTestMixin:
    """Shared JSON request and authentication helpers for API RED tests."""

    def post_json(self, path, payload, headers=None):
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            headers=headers or {},
        )

    def put_json(self, path, payload, headers=None):
        return self.client.put(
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


class AuthApiTests(ApiTestMixin, TestCase):
    """Tests for user registration, JWT login, refresh, and profile endpoints."""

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


class EventApiRedTests(ApiTestMixin, TestCase):
    """RED tests for protected event management, listing, and search endpoints."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="AdminPassword123!",
        )
        self.user = User.objects.create_user(
            username="regular_user",
            email="user@example.com",
            password="UserPassword123!",
        )
        self.future_iso = (timezone.now() + timedelta(days=7)).isoformat()
        self.past_iso = (timezone.now() - timedelta(days=2)).isoformat()

    def _event_payload(self, code="EVT-001", date_time=None, seats=100):
        return {
            "event_code": code,
            "name": "Django Summit",
            "venue": "Main Hall",
            "category": "conference",
            "date_time": date_time or self.future_iso,
            "ticket_price": "49.99",
            "seats_available": seats,
        }

    def test_get_events_requires_authentication(self):
        response = self.client.get("/api/events")
        self.assertEqual(response.status_code, 401)

    def test_search_events_requires_authentication(self):
        response = self.client.get("/api/events/search?name=Django")
        self.assertEqual(response.status_code, 401)

    def test_create_event_requires_authentication(self):
        response = self.post_json("/api/events", self._event_payload())
        self.assertEqual(response.status_code, 401)

    def test_non_admin_user_cannot_create_event(self):
        headers = self.auth_headers_for("regular_user", "UserPassword123!")
        response = self.post_json("/api/events", self._event_payload(), headers)
        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_event_and_duplicate_code_is_rejected(self):
        headers = self.auth_headers_for("admin_user", "AdminPassword123!")

        first = self.post_json(
            "/api/events", self._event_payload(code="EVT-UNIQ"), headers
        )
        self.assertEqual(first.status_code, 201)

        duplicate = self.post_json(
            "/api/events", self._event_payload(code="EVT-UNIQ"), headers
        )
        self.assertEqual(duplicate.status_code, 400)

    def test_admin_can_update_and_delete_event(self):
        headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        created = self.post_json(
            "/api/events", self._event_payload(code="EVT-CRUD"), headers
        )
        self.assertEqual(created.status_code, 201)
        event_id = created.json()["id"]

        updated = self.put_json(
            f"/api/events/{event_id}",
            self._event_payload(code="EVT-CRUD", seats=150),
            headers,
        )
        self.assertEqual(updated.status_code, 200)

        deleted = self.client.delete(f"/api/events/{event_id}", headers=headers)
        self.assertIn(deleted.status_code, (200, 204))

    def test_list_events_excludes_past_events(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        self.post_json(
            "/api/events",
            self._event_payload(code="EVT-PAST", date_time=self.past_iso),
            admin_headers,
        )
        self.post_json(
            "/api/events",
            self._event_payload(code="EVT-FUT", date_time=self.future_iso),
            admin_headers,
        )

        user_headers = self.auth_headers_for("regular_user", "UserPassword123!")
        response = self.client.get("/api/events", headers=user_headers)
        self.assertEqual(response.status_code, 200)
        codes = [item["event_code"] for item in response.json()]
        self.assertIn("EVT-FUT", codes)
        self.assertNotIn("EVT-PAST", codes)


class BookingApiRedTests(ApiTestMixin, TestCase):
    """RED tests for booking, seat management, and cancellation business rules."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="AdminPassword123!",
        )
        self.user = User.objects.create_user(
            username="buyer_one",
            email="buyer1@example.com",
            password="BuyerPassword123!",
        )
        self.other_user = User.objects.create_user(
            username="buyer_two",
            email="buyer2@example.com",
            password="BuyerPassword123!",
        )
        self.future_iso = (timezone.now() + timedelta(days=5)).isoformat()
        self.past_iso = (timezone.now() - timedelta(days=1)).isoformat()

    def test_book_endpoint_requires_authentication(self):
        response = self.post_json("/api/events/1/book", {"tickets": 2})
        self.assertEqual(response.status_code, 401)

    def test_add_seats_endpoint_requires_authentication(self):
        response = self.post_json("/api/events/1/add-seats", {"seats": 25})
        self.assertEqual(response.status_code, 401)

    def test_my_bookings_endpoint_requires_authentication(self):
        response = self.client.get("/api/bookings/me")
        self.assertEqual(response.status_code, 401)

    def test_cancel_booking_endpoint_requires_authentication(self):
        response = self.post_json("/api/bookings/1/cancel", {})
        self.assertEqual(response.status_code, 401)

    def test_booking_validates_ticket_counts_and_updates_seats(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        event_resp = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-BOOK",
                "name": "Rock Concert",
                "venue": "Arena",
                "category": "concert",
                "date_time": self.future_iso,
                "ticket_price": "50.00",
                "seats_available": 5,
            },
            admin_headers,
        )
        self.assertEqual(event_resp.status_code, 201)
        event_id = event_resp.json()["id"]

        buyer_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")

        for invalid_tickets in (0, -2, 1.5, 6):
            with self.subTest(tickets=invalid_tickets):
                bad = self.post_json(
                    f"/api/events/{event_id}/book",
                    {"tickets": invalid_tickets},
                    buyer_headers,
                )
                self.assertEqual(bad.status_code, 400)

        booked = self.post_json(
            f"/api/events/{event_id}/book",
            {"tickets": 2},
            buyer_headers,
        )
        self.assertIn(booked.status_code, (200, 201))
        self.assertEqual(str(booked.json()["total_price"]), "100.00")
        self.assertEqual(booked.json()["status"], "confirmed")

    def test_booking_past_event_is_rejected(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        event_resp = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-OLD",
                "name": "Past Show",
                "venue": "Theatre",
                "category": "theatre",
                "date_time": self.past_iso,
                "ticket_price": "25.00",
                "seats_available": 10,
            },
            admin_headers,
        )
        self.assertEqual(event_resp.status_code, 201)
        event_id = event_resp.json()["id"]

        buyer_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")
        response = self.post_json(
            f"/api/events/{event_id}/book",
            {"tickets": 1},
            buyer_headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_cancel_booking_enforces_ownership_and_prevents_double_cancel(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        event_resp = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-CAN",
                "name": "Sports Finals",
                "venue": "Stadium",
                "category": "sports",
                "date_time": self.future_iso,
                "ticket_price": "30.00",
                "seats_available": 10,
            },
            admin_headers,
        )
        self.assertEqual(event_resp.status_code, 201)
        event_id = event_resp.json()["id"]

        owner_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")
        other_headers = self.auth_headers_for("buyer_two", "BuyerPassword123!")

        booked = self.post_json(
            f"/api/events/{event_id}/book",
            {"tickets": 3},
            owner_headers,
        )
        self.assertIn(booked.status_code, (200, 201))
        booking_id = booked.json()["id"]

        forbidden = self.post_json(
            f"/api/bookings/{booking_id}/cancel", {}, other_headers
        )
        self.assertEqual(forbidden.status_code, 403)

        cancelled = self.post_json(
            f"/api/bookings/{booking_id}/cancel", {}, owner_headers
        )
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json()["status"], "cancelled")

        second_cancel = self.post_json(
            f"/api/bookings/{booking_id}/cancel", {}, owner_headers
        )
        self.assertEqual(second_cancel.status_code, 400)


class SoftDeleteHistoryRedTests(ApiTestMixin, TestCase):
    """RED tests for DB-level soft deletion (is_deleted) to preserve history."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin_soft_delete",
            email="admin_sd@example.com",
            password="AdminPassword123!",
        )
        self.user = User.objects.create_user(
            username="buyer_soft_delete",
            email="buyer_sd@example.com",
            password="BuyerPassword123!",
        )
        self.future_iso = (timezone.now() + timedelta(days=10)).isoformat()

    def test_models_define_is_deleted_flag_defaulting_to_false(self):
        from core import models

        for model_name in ("User", "Event", "Booking"):
            with self.subTest(model=model_name):
                model_cls = getattr(models, model_name, None)
                self.assertIsNotNone(
                    model_cls,
                    f"Expected core.models.{model_name} to exist.",
                )
                field_names = {f.name for f in model_cls._meta.get_fields()}
                self.assertIn(
                    "is_deleted",
                    field_names,
                    f"{model_name} must define an is_deleted flag.",
                )
                is_deleted_field = model_cls._meta.get_field("is_deleted")
                self.assertIs(is_deleted_field.get_default(), False)

    def test_delete_event_sets_is_deleted_preserves_history_and_hides_from_api(self):
        from core import models

        admin_headers = self.auth_headers_for(
            "admin_soft_delete", "AdminPassword123!"
        )
        created = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-SOFTDEL",
                "name": "Archived Jazz Night",
                "venue": "Blue Note",
                "category": "concert",
                "date_time": self.future_iso,
                "ticket_price": "40.00",
                "seats_available": 20,
            },
            admin_headers,
        )
        self.assertEqual(created.status_code, 201)
        event_id = created.json()["id"]

        buyer_headers = self.auth_headers_for(
            "buyer_soft_delete", "BuyerPassword123!"
        )
        booking_resp = self.post_json(
            f"/api/events/{event_id}/book",
            {"tickets": 2},
            buyer_headers,
        )
        self.assertIn(booking_resp.status_code, (200, 201))
        booking_id = booking_resp.json()["id"]

        deleted = self.client.delete(
            f"/api/events/{event_id}", headers=admin_headers
        )
        self.assertIn(deleted.status_code, (200, 204))

        event_cls = getattr(models, "Event", None)
        booking_cls = getattr(models, "Booking", None)
        self.assertIsNotNone(event_cls)
        self.assertIsNotNone(booking_cls)

        # Row must remain in the DB with is_deleted=True instead of hard deletion.
        db_event = event_cls._base_manager.get(pk=event_id)
        self.assertTrue(db_event.is_deleted)

        # Historical booking linked to the soft-deleted event must remain intact.
        db_booking = booking_cls._base_manager.get(pk=booking_id)
        self.assertFalse(db_booking.is_deleted)

        # Soft-deleted events must be excluded from listing, search, and booking.
        list_resp = self.client.get("/api/events", headers=buyer_headers)
        self.assertEqual(list_resp.status_code, 200)
        self.assertNotIn(
            "EVT-SOFTDEL",
            [item["event_code"] for item in list_resp.json()],
        )

        search_resp = self.client.get(
            "/api/events/search?name=Archived", headers=buyer_headers
        )
        self.assertEqual(search_resp.status_code, 200)
        self.assertNotIn(
            "EVT-SOFTDEL",
            [item["event_code"] for item in search_resp.json()],
        )

        book_deleted = self.post_json(
            f"/api/events/{event_id}/book",
            {"tickets": 1},
            buyer_headers,
        )
        self.assertIn(book_deleted.status_code, (400, 404))
