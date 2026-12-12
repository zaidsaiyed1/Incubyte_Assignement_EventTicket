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
# Domain API & business-rule tests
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


class EventApiTests(ApiTestMixin, TestCase):
    """Tests for protected event management, listing, and search endpoints."""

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

    def test_list_and_search_include_todays_started_event_but_reject_booking(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        now = timezone.now()
        today_started_iso = now.replace(hour=0, minute=1, second=0, microsecond=0).isoformat()
        if now.hour == 0 and now.minute < 2:
            today_started_iso = (now - timedelta(seconds=30)).isoformat()

        self.post_json(
            "/api/events",
            self._event_payload(code="EVT-YESTERDAY", date_time=self.past_iso),
            admin_headers,
        )
        today_resp = self.post_json(
            "/api/events",
            {
                **self._event_payload(code="EVT-TODAY", date_time=today_started_iso),
                "event_enddate": (now + timedelta(hours=4)).isoformat(),
            },
            admin_headers,
        )
        self.assertEqual(today_resp.status_code, 201)
        today_id = today_resp.json()["id"]

        user_headers = self.auth_headers_for("regular_user", "UserPassword123!")
        list_resp = self.client.get("/api/events", headers=user_headers)
        self.assertEqual(list_resp.status_code, 200)
        codes = [item["event_code"] for item in list_resp.json()]
        self.assertIn("EVT-TODAY", codes)
        self.assertNotIn("EVT-YESTERDAY", codes)

        search_resp = self.client.get("/api/events/search", headers=user_headers)
        self.assertEqual(search_resp.status_code, 200)
        self.assertIn("EVT-TODAY", [item["event_code"] for item in search_resp.json()])

        book_started = self.post_json(
            f"/api/events/{today_id}/book", {"tickets": 1}, user_headers
        )
        self.assertEqual(book_started.status_code, 400)

    def test_search_events_filters_by_name_venue_category_date_range_and_price_range(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        early_iso = (timezone.now() + timedelta(days=3)).isoformat()
        late_iso = (timezone.now() + timedelta(days=20)).isoformat()

        self.post_json(
            "/api/events",
            {
                "event_code": "EVT-SRCH-1",
                "name": "Symphony Live",
                "venue": "Grand Theatre",
                "category": "concert",
                "date_time": early_iso,
                "ticket_price": "40.00",
                "seats_available": 50,
            },
            admin_headers,
        )
        self.post_json(
            "/api/events",
            {
                "event_code": "EVT-SRCH-2",
                "name": "Tech Summit",
                "venue": "Convention Center",
                "category": "conference",
                "date_time": late_iso,
                "ticket_price": "150.00",
                "seats_available": 80,
            },
            admin_headers,
        )

        user_headers = self.auth_headers_for("regular_user", "UserPassword123!")

        by_name = self.client.get("/api/events/search?name=Symphony", headers=user_headers)
        self.assertEqual(by_name.status_code, 200)
        self.assertEqual([e["event_code"] for e in by_name.json()], ["EVT-SRCH-1"])

        by_venue = self.client.get("/api/events/search?venue=Convention", headers=user_headers)
        self.assertEqual(by_venue.status_code, 200)
        self.assertEqual([e["event_code"] for e in by_venue.json()], ["EVT-SRCH-2"])

        by_category = self.client.get("/api/events/search?category=concert", headers=user_headers)
        self.assertEqual(by_category.status_code, 200)
        self.assertEqual([e["event_code"] for e in by_category.json()], ["EVT-SRCH-1"])

        by_price = self.client.get(
            "/api/events/search?min_price=100&max_price=200", headers=user_headers
        )
        self.assertEqual(by_price.status_code, 200)
        self.assertEqual([e["event_code"] for e in by_price.json()], ["EVT-SRCH-2"])

        start_date = (timezone.now() + timedelta(days=1)).date().isoformat()
        end_date = (timezone.now() + timedelta(days=10)).date().isoformat()
        by_date = self.client.get(
            f"/api/events/search?start_date={start_date}&end_date={end_date}",
            headers=user_headers,
        )
        self.assertEqual(by_date.status_code, 200)
        self.assertEqual([e["event_code"] for e in by_date.json()], ["EVT-SRCH-1"])

    def test_non_admin_cannot_update_or_delete_event(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        created = self.post_json(
            "/api/events", self._event_payload(code="EVT-PERM"), admin_headers
        )
        self.assertEqual(created.status_code, 201)
        event_id = created.json()["id"]

        user_headers = self.auth_headers_for("regular_user", "UserPassword123!")
        upd = self.put_json(
            f"/api/events/{event_id}",
            self._event_payload(code="EVT-PERM", seats=200),
            user_headers,
        )
        self.assertEqual(upd.status_code, 403)

        del_resp = self.client.delete(f"/api/events/{event_id}", headers=user_headers)
        self.assertEqual(del_resp.status_code, 403)

    def test_update_event_rejects_duplicate_event_code_with_400(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        self.post_json("/api/events", self._event_payload(code="EVT-A"), admin_headers)
        second = self.post_json(
            "/api/events", self._event_payload(code="EVT-B"), admin_headers
        )
        self.assertEqual(second.status_code, 201)
        second_id = second.json()["id"]

        dup_upd = self.put_json(
            f"/api/events/{second_id}",
            self._event_payload(code="EVT-A"),
            admin_headers,
        )
        self.assertEqual(dup_upd.status_code, 400)

    def test_event_rejects_negative_price_or_seats_or_end_before_start(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        bad_price = self._event_payload(code="EVT-BAD1")
        bad_price["ticket_price"] = "-10.00"
        self.assertEqual(
            self.post_json("/api/events", bad_price, admin_headers).status_code, 400
        )

        bad_seats = self._event_payload(code="EVT-BAD2", seats=-5)
        self.assertEqual(
            self.post_json("/api/events", bad_seats, admin_headers).status_code, 400
        )

        bad_dates = self._event_payload(code="EVT-BAD3")
        bad_dates["event_startdate"] = self.future_iso
        bad_dates["event_enddate"] = self.past_iso
        self.assertEqual(
            self.post_json("/api/events", bad_dates, admin_headers).status_code, 400
        )


class BookingApiTests(ApiTestMixin, TestCase):
    """Tests for booking, seat management, and cancellation business rules."""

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

        from core.models import Event

        event = Event.objects.get(pk=event_id)
        self.assertEqual(event.event_seats_available, 3)

    def test_invalid_booking_does_not_modify_seats_available(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        event_resp = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-NOCHG",
                "name": "No Change Event",
                "venue": "Hall B",
                "category": "concert",
                "date_time": self.future_iso,
                "ticket_price": "20.00",
                "seats_available": 4,
            },
            admin_headers,
        )
        self.assertEqual(event_resp.status_code, 201)
        event_id = event_resp.json()["id"]

        buyer_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")
        for bad_payload in ({"tickets": 0}, {"tickets": -3}, {"tickets": 5}, {}):
            resp = self.post_json(
                f"/api/events/{event_id}/book", bad_payload, buyer_headers
            )
            self.assertEqual(resp.status_code, 400)

        from core.models import Event

        self.assertEqual(Event.objects.get(pk=event_id).event_seats_available, 4)

    def test_admin_can_add_seats_and_non_admin_or_invalid_count_rejected(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        event_resp = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-SEATS",
                "name": "Add Seats Show",
                "venue": "Arena",
                "category": "sports",
                "date_time": self.future_iso,
                "ticket_price": "35.00",
                "seats_available": 10,
            },
            admin_headers,
        )
        self.assertEqual(event_resp.status_code, 201)
        event_id = event_resp.json()["id"]

        buyer_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")
        self.assertEqual(
            self.post_json(
                f"/api/events/{event_id}/add-seats", {"seats": 25}, buyer_headers
            ).status_code,
            403,
        )

        for bad_seats in (0, -5, 1.5, "ten"):
            self.assertEqual(
                self.post_json(
                    f"/api/events/{event_id}/add-seats",
                    {"seats": bad_seats},
                    admin_headers,
                ).status_code,
                400,
            )

        added = self.post_json(
            f"/api/events/{event_id}/add-seats", {"seats": 50}, admin_headers
        )
        self.assertEqual(added.status_code, 200)
        self.assertEqual(added.json()["seats_available"], 60)

    def test_my_bookings_returns_only_logged_in_users_bookings(self):
        admin_headers = self.auth_headers_for("admin_user", "AdminPassword123!")
        event_resp = self.post_json(
            "/api/events",
            {
                "event_code": "EVT-MINE",
                "name": "My Bookings Show",
                "venue": "Club",
                "category": "concert",
                "date_time": self.future_iso,
                "ticket_price": "25.00",
                "seats_available": 20,
            },
            admin_headers,
        )
        self.assertEqual(event_resp.status_code, 201)
        event_id = event_resp.json()["id"]

        buyer1_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")
        buyer2_headers = self.auth_headers_for("buyer_two", "BuyerPassword123!")

        b1 = self.post_json(
            f"/api/events/{event_id}/book", {"tickets": 2}, buyer1_headers
        )
        b2 = self.post_json(
            f"/api/events/{event_id}/book", {"tickets": 1}, buyer2_headers
        )
        self.assertIn(b1.status_code, (200, 201))
        self.assertIn(b2.status_code, (200, 201))

        my_resp = self.client.get("/api/bookings/me", headers=buyer1_headers)
        self.assertEqual(my_resp.status_code, 200)
        booking_ids = [item["id"] for item in my_resp.json()]
        self.assertEqual(booking_ids, [b1.json()["id"]])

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

        from core.models import Event

        self.assertEqual(Event.objects.get(pk=event_id).event_seats_available, 10)

    def test_cancel_booking_after_event_started_is_rejected(self):
        from core.models import Booking, Category, Event

        cat = Category.objects.create(category_name="conference")
        started_event = Event.objects.create(
            event_code="EVT-STARTED",
            event_name="Already Started",
            event_venue="Room 1",
            category_id=cat,
            event_startdate=self.past_iso,
            event_enddate=self.future_iso,
            event_ticket_price="20.00",
            event_seats_available=5,
        )
        booking = Booking.objects.create(
            event_id=started_event,
            booking_seats=2,
            user=self.user,
            total_price="40.00",
            status="confirmed",
        )

        owner_headers = self.auth_headers_for("buyer_one", "BuyerPassword123!")
        resp = self.post_json(
            f"/api/bookings/{booking.booking_id}/cancel", {}, owner_headers
        )
        self.assertEqual(resp.status_code, 400)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "confirmed")


class CategoryApiTests(ApiTestMixin, TestCase):
    """Tests for category listing, admin CRUD, and soft deletion."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="cat_admin", password="AdminPassword123!"
        )
        self.user = User.objects.create_user(
            username="cat_user", password="UserPassword123!"
        )

    def test_categories_require_auth_and_admin_for_mutations_and_soft_delete(self):
        self.assertEqual(self.client.get("/api/categories").status_code, 401)

        user_headers = self.auth_headers_for("cat_user", "UserPassword123!")
        admin_headers = self.auth_headers_for("cat_admin", "AdminPassword123!")

        self.assertEqual(
            self.post_json(
                "/api/categories", {"name": "Workshop"}, user_headers
            ).status_code,
            403,
        )

        created = self.post_json(
            "/api/categories", {"name": "Workshop"}, admin_headers
        )
        self.assertEqual(created.status_code, 201)
        cat_id = created.json()["id"]

        listed = self.client.get("/api/categories", headers=user_headers)
        self.assertEqual(listed.status_code, 200)
        self.assertIn("Workshop", [c["name"] for c in listed.json()])

        deleted = self.client.delete(f"/api/categories/{cat_id}", headers=admin_headers)
        self.assertIn(deleted.status_code, (200, 204))

        from core.models import Category

        self.assertTrue(Category.objects.get(pk=cat_id).is_deleted)
        after_delete = self.client.get("/api/categories", headers=user_headers)
        self.assertNotIn("Workshop", [c["name"] for c in after_delete.json()])


class SoftDeleteHistoryTests(ApiTestMixin, TestCase):
    """Tests for DB-level soft deletion (is_deleted) to preserve history."""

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
        from accounts import models as accounts_models
        from core import models as core_models

        for module, module_label, model_name in (
            (accounts_models, "accounts.models", "User"),
            (core_models, "core.models", "Event"),
            (core_models, "core.models", "Booking"),
        ):
            with self.subTest(model=model_name):
                model_cls = getattr(module, model_name, None)
                self.assertIsNotNone(
                    model_cls,
                    f"Expected {module_label}.{model_name} to exist.",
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
