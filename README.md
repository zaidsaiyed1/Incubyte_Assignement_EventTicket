# StagePass — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **Django REST Framework + SimpleJWT** on the backend and a **React + Vite + Tailwind CSS** single-page application (SPA) on the frontend, developed following Test-Driven Development (TDD).

---

## Table of Contents

- [Project Overview](#project-overview)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Step-by-Step Local Setup & Run Guide](#step-by-step-local-setup--run-guide)
- [Using the Application](#using-the-application)
- [REST API Endpoints](#rest-api-endpoints)
- [Running Tests & Production Build](#running-tests--production-build)
- [Screenshots & Video Demo](#screenshots--video-demo)
- [My AI Usage](#my-ai-usage)

---

## Project Overview

- **Authentication & Role Management (`accounts`)**:
  - Custom `User` model extending `AbstractUser` with `role` (`user` / `admin`) and `is_deleted` soft-delete tracking.
  - Stateless JWT authentication (`access` + `refresh` tokens) via `djangorestframework-simplejwt`.
- **Events, Categories & Bookings (`core`)**:
  - Protected REST APIs for creating, updating, soft-deleting, listing, and multi-filter searching events.
  - Atomic ticket booking and cancellation with row locking (`select_for_update`), whole-number seat validation, past/started event guards, owner-only cancellation before event start, and automatic seat restoration.
- **React + Tailwind SPA (`frontend`)**:
  - Protected client routes (`/`, `/bookings`, `/admin`, `/login`, `/register`) with automatic JWT token refresh on `401`.
  - Upcoming events dashboard with filter bar, ticket booking modal, booking history & cancellation view, and an Admin Console for events, seat capacity, and categories.

---

## Project Structure

```text
Event_Ticket_Assigment/
├── requirements.txt             # Pinned Python/Django dependencies
├── TEST_REPORT.md               # Latest backend & frontend test report
├── prompts/                     # Raw, unedited AI session transcript(s)
├── eventticket/                 # Django project root
│   ├── manage.py
│   ├── db.sqlite3               # Local SQLite database (ignored in Git)
│   ├── eventticket/             # Settings & root URL routing
│   ├── accounts/                # Custom User model, JWT auth & registration APIs + tests
│   └── core/                    # Category, Event, Booking models, DRF views/serializers + tests
└── frontend/                    # Vite + React 19 + Tailwind CSS v4 SPA
    ├── package.json
    ├── vite.config.js           # Dev proxy (/api -> http://127.0.0.1:8000) & Vitest config
    └── src/
        ├── api/                 # Fetch client with automatic JWT refresh
        ├── context/             # AuthContext session management
        ├── components/          # Navbar, ProtectedRoute, EventCard, BookingModal, Admin forms
        └── pages/               # Login, Register, Events, My Bookings, Admin Console + tests
```

---

## Prerequisites

- **Python**: `3.11+`
- **Node.js**: `20+` (includes `npm`)
- **Git**: for cloning/version control

---

## Step-by-Step Local Setup & Run Guide

You will run the **Django backend** on port `8000` and the **Vite React frontend** on port `5173`. Vite proxies all `/api/*` requests directly to `http://127.0.0.1:8000`.

### 1. Clone / Open the Repository Root

```powershell
cd Event_Ticket_Assigment
```

### 2. Backend Setup (Terminal 1)

1. **Create a Python virtual environment** *(skip if `env/` already exists locally)*:

   ```powershell
   python -m venv env
   ```

2. **Activate the virtual environment**:
   - **Windows PowerShell**:
     ```powershell
     .\env\Scripts\Activate.ps1
     ```
   - **Windows Command Prompt (CMD)**:
     ```cmd
     env\Scripts\activate.bat
     ```
   - **macOS / Linux**:
     ```bash
     source env/bin/activate
     ```

3. **Install backend Python dependencies** using the root `requirements.txt`:

   ```powershell
   pip install -r requirements.txt
   ```

4. **Move into the Django project directory and apply database migrations**:

   ```powershell
   cd eventticket
   python manage.py migrate
   ```

5. *(Optional)* **Create a Django superuser** for Django Admin (`/admin/`) or API admin testing:

   ```powershell
   python manage.py createsuperuser
   ```

6. **Start the Django development server**:

   ```powershell
   python manage.py runserver
   ```

   The backend API is now live at **`http://127.0.0.1:8000/`** (and Django Admin at **`http://127.0.0.1:8000/admin/`**).

### 3. Frontend Setup (Terminal 2)

Open a **second terminal** in `Event_Ticket_Assigment/`:

1. **Move into the `frontend` folder**:

   ```powershell
   cd frontend
   ```

2. **Install Node dependencies**:
   - On **Windows PowerShell** (use `npm.cmd` if `.ps1` script execution is restricted):
     ```powershell
     npm.cmd install
     ```
   - On **macOS / Linux / Git Bash**:
     ```bash
     npm install
     ```

3. **Start the Vite development server**:
   - On **Windows PowerShell**:
     ```powershell
     npm.cmd run dev
     ```
   - On **macOS / Linux / Git Bash**:
     ```bash
     npm run dev
     ```

4. **Open the app in your browser**:
   Navigate to **`http://localhost:5173`**.

---

## Using the Application

1. **Register or Sign In**:
   - Visit `http://localhost:5173/register` to create an account.
   - Choose **`Admin (Organizer)`** to unlock the **Admin** navigation tab (`/admin`), or **`User (Attendee)`** to browse and book tickets.
2. **Create Categories & Events (Admin)**:
   - Open **`http://localhost:5173/admin`**.
   - Add categories (e.g., `concert`, `conference`, `sports`, `theatre`), create new events with future dates, edit existing events, add seats, or soft-delete events.
3. **Browse, Filter & Book Events (User/Admin)**:
   - Open **`http://localhost:5173/`** (`Events`).
   - Filter by event name, venue, category, date range, or price range.
   - Click **Book tickets**, choose ticket count, verify the live price preview, and confirm.
   - Events that are sold out or already started show a disabled button (`Sold out` / `Event started`).
4. **View & Cancel Bookings**:
   - Open **`http://localhost:5173/bookings`** (`My Bookings`).
   - Confirmed bookings for events that have not started yet include a **Cancel booking** button, which updates status to `cancelled` and returns seats to the event.

---

## REST API Endpoints

### Authentication (`/api/auth/*`)
| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public | Register a user (`role`: `user` or `admin`) & return JWT tokens |
| `POST` | `/api/auth/login` | Public | Authenticate & obtain `access` + `refresh` tokens + user profile |
| `POST` | `/api/auth/refresh` | Public | Exchange valid `refresh` token for a new `access` token |
| `GET` | `/api/auth/me` | Authenticated | Return current logged-in user summary |

### Events & Categories (`/api/events*`, `/api/categories*`)
| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/events` | Authenticated | List upcoming & today's active events |
| `POST` | `/api/events` | Admin | Create a new event (unique `event_code`) |
| `GET` | `/api/events/search` | Authenticated | Search by `name`, `venue`, `category`, `start_date`/`end_date`, `min_price`/`max_price` |
| `GET` | `/api/events/:id` | Authenticated | Retrieve an active event |
| `PUT` | `/api/events/:id` | Admin | Update an active event |
| `DELETE` | `/api/events/:id` | Admin | Soft-delete an event (`is_deleted=True`) |
| `GET` | `/api/categories` | Authenticated | List active categories |
| `POST` | `/api/categories` | Admin | Create a category |
| `PUT` / `DELETE` | `/api/categories/:id` | Admin | Update or soft-delete a category |

### Bookings & Seats (`/api/events/:id/*`, `/api/bookings/*`)
| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/events/:id/book` | Authenticated | Book whole-number tickets (`>= 1`, `<= seats_available`, not past/started) |
| `POST` | `/api/events/:id/add-seats` | Admin | Add seats (`>= 1`) to an active event |
| `GET` | `/api/bookings/me` | Authenticated | View logged-in user's bookings |
| `POST` | `/api/bookings/:id/cancel` | Booking Owner | Cancel confirmed booking before event start & restore seats |

---

## Running Tests & Production Build

See [TEST_REPORT.md](./TEST_REPORT.md) for the full recorded verification report.

### Backend Tests (Django)
```powershell
cd Event_Ticket_Assigment\eventticket
..\env\Scripts\python.exe manage.py test -v 2
```
Latest run: **52 tests passed** (`OK`).

### Frontend Tests & Build (Vitest + Vite)
```powershell
cd Event_Ticket_Assigment\frontend
npm.cmd test
npm.cmd run build
```
Latest run: **5 test files / 12 tests passed**, and production bundle built cleanly into `frontend/dist/`.

---

## Screenshots & Video Demo

### Video Demo
- **Walkthrough Video**: <!-- Paste your video demo link or GitHub video upload here -->

### Application Screenshots
<!-- Drag and drop or paste your screenshots directly below on GitHub -->

#### 1. Login & Registration
<!-- Paste Login / Register screenshot here -->

#### 2. Upcoming Events & Search Filters
<!-- Paste Upcoming Events Dashboard screenshot here -->

#### 3. Ticket Booking Modal
<!-- Paste Booking Modal screenshot here -->

#### 4. My Bookings & Cancellation
<!-- Paste My Bookings screenshot here -->

#### 5. Admin Console (Events, Seats & Categories)
<!-- Paste Admin Console screenshot here -->

---

## My AI Usage

### AI Tools Used
- **Antigravity (Google DeepMind / Gemini)** — used interactively inside the IDE throughout backend architecture refinement, TDD cycles, frontend React implementation, debugging, and documentation.
- Raw session transcripts are preserved in [`prompts/`](./prompts/).

### How AI Was Used
1. **Requirements Analysis & Architectural Decisions (`/grill-me`)**:
   - Reviewed the assessment PDF requirements and clarified database schema choices (`Category`, `Event`, `Booking`, soft-delete `is_deleted` history tracking).
   - Walked through design trade-offs for JWT authentication (`AbstractUser` + `djangorestframework-simplejwt`), separating `accounts` from `core` business logic, and designing the Vite + React + Tailwind SPA routing and admin workflow.
2. **Test-Driven Development (Red–Green–Refactor)**:
   - Drafted RED test cases first for authentication, protected endpoints, unique `event_code`, seat validation, past-event guards, cancellation ownership/timing, soft deletion, and frontend flows (JWT refresh client, auth routing, event filtering, booking modal, bookings cancellation, and admin console).
   - Iteratively implemented and refactored DRF views/serializers and React components until all 52 backend tests and 12 frontend tests passed.
3. **Debugging & Edge-Case Resolution**:
   - Resolved Django migration issues, separated `accounts` models/URLs cleanly from `core` (fixing `urls.W002` leading-slash routing and `/admin/core/user/` vs `/admin/accounts/user/`), added Node 26 `localStorage` polyfill for Vitest jsdom tests, and updated event listing so today's ongoing/started events display with disabled booking controls.
4. **Documentation**:
   - Structured `README.md`, `.gitignore`, and `TEST_REPORT.md` using verified project files and live test outputs.

### Reflection on AI Impact
Using AI in structured `/grill-me` and `/test-driven-development` loops significantly accelerated boilerplate creation (DRF serializers, React forms, and Vitest mocks) and surfaced subtle edge cases early (such as boolean/float ticket validation, `select_for_update()` locking on concurrent bookings, today's started-event visibility, and keeping soft-deleted historical rows intact). Every design choice, migration, and test result still required careful human verification—reviewing generated code line-by-line, running migrations and servers manually, and testing the live browser flow end-to-end.
