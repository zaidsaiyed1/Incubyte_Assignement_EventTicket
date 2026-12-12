# Test Report — Event Ticket Booking System

Generated: 2026-12-12  
Status: **PASS (All automated backend and frontend suites passing)**

---

## Summary

| Suite | Scope | Command | Result | Duration |
|---|---|---|---|---|
| **Backend (Django + DRF)** | `accounts` + `core` (Auth, Events, Search, Bookings, Categories, Soft Delete, Routing) | `..\env\Scripts\python.exe manage.py test -v 2` | **52 / 52 passed** (`OK`, 0 system check issues) | 88.308s |
| **Frontend (Vitest + RTL)** | API JWT refresh client, Auth routing/forms, Events & Search, Booking modal, My Bookings cancel rules, Admin CRUD/Seats/Categories (jsdom with mocked `fetch`) | `npm.cmd test` | **5 files / 12 tests passed** | 20.85s |
| **Frontend Production Build** | Vite bundle + Tailwind CSS v4 | `npm.cmd run build` | **Built cleanly** (`dist/index.html`, CSS, JS) | 11.40s |

---

## 1. Backend Test Suite (`52 passed`)

Command run from `Event_Ticket_Assigment/eventticket/`:

```powershell
..\env\Scripts\python.exe manage.py test -v 2
```

### Coverage Breakdown

- **`accounts.tests.AuthApiTests` (16 tests — all `ok`)**
  - `test_auth_user_model_lives_in_accounts_app_not_core`
  - `test_create_superuser_assigns_admin_role`
  - `test_soft_deleted_user_save_syncs_is_active_false`
  - `test_register_defaults_role_to_user_and_returns_user_and_tokens`
  - `test_register_allows_explicit_admin_role`
  - `test_register_rejects_invalid_role_with_400`
  - `test_register_rejects_password_shorter_than_8_chars_with_400`
  - `test_register_accepts_simple_8_char_password`
  - `test_register_rejects_duplicate_username_with_400`
  - `test_login_returns_tokens_and_user_profile_for_valid_credentials`
  - `test_login_rejects_invalid_credentials_with_401`
  - `test_login_rejects_soft_deleted_user_with_401`
  - `test_refresh_returns_new_access_token`
  - `test_refresh_rejects_soft_deleted_user_with_401`
  - `test_me_returns_authenticated_user_profile`
  - `test_me_rejects_unauthenticated_and_soft_deleted_user_with_401`

- **`core.tests.EventApiTests` (12 tests — all `ok`)**
  - Auth & Admin RBAC checks (`401` unauthenticated, `403` non-admin on create/update/delete)
  - Unique `event_code` enforcement on both `POST` and `PUT`
  - Validation of negative price, negative seats, and `event_enddate < event_startdate`
  - Filtering out past-day events while surfacing today's ongoing/started events (with booking rejected)
  - Multi-filter search (`name`, `venue`, `category`, date range, price range)

- **`core.tests.BookingApiTests` (11 tests — all `ok`)**
  - Auth checks across book, add-seats, my-bookings, and cancel endpoints (`401`)
  - Whole-number `tickets >= 1` validation (`0`, negative, float, exceeding available seats rejected with `400` and zero DB seat mutation)
  - Rejection of past/started event bookings (`400`)
  - Admin-only `add-seats` with positive whole-number validation
  - `GET /api/bookings/me` scoped to authenticated user
  - Owner-only cancellation (`403` for other users), double-cancel prevention (`400`), post-start cancellation prevention (`400`), and atomic seat restoration

- **`core.tests.CategoryApiTests` (1 test — `ok`)**
  - Category auth, Admin-only mutations, and `is_deleted` soft delete

- **`core.tests.SoftDeleteHistoryTests` (2 tests — all `ok`)**
  - `is_deleted` defaults on `User`, `Event`, and `Booking`
  - Soft-deleting an event retains DB row & booking history while hiding it from list/search/booking endpoints

- **`core.tests.Home*` & `ProjectRoutingSmokeTests` (10 tests — all `ok`)**
  - Home endpoint HTTP method safety (`GET`/`HEAD` `200`, others `405`), URL resolution, admin redirect, and `404` smoke checks

---

## 2. Frontend Test Suite & Build (`12 passed`)

Commands run from `Event_Ticket_Assigment/frontend/`:

```powershell
npm.cmd test
npm.cmd run build
```

### Passing Test Files

- `src/api/client.test.js` (3 tests): Bearer token injection, automatic `401` JWT refresh & request retry, token cleanup on failed refresh.
- `src/pages/AuthPages.test.jsx` (4 tests): Protected route redirect to `/login`, sign-in flow, registration with selectable role, and non-admin `/admin` guard.
- `src/pages/EventsPage.test.jsx` (3 tests): Event listing & disabled `Sold out` / `Event started` states, search filter query params & reset, booking modal price calculation & seat decrement.
- `src/pages/BookingsPage.test.jsx` (1 test): User booking list and cancel eligibility guards (`confirmed` + future start only).
- `src/pages/AdminPage.test.jsx` (1 test): Admin event creation, add seats, soft delete, and category creation.

### Production Build Output

- `dist/index.html` (`0.48 kB`)
- `dist/assets/index-Dh0DnstR.css` (`19.84 kB`)
- `dist/assets/index-Ct7CPyuX.js` (`313.93 kB`)
