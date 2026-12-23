# The Best Schedule

Web back end for **online booking at beauty and aesthetics salons**, built with Python, Flask, Flask-Login, SQLAlchemy and SQLite.

The goal is to replace manual booking (WhatsApp and phone calls) with a system where customers see the salon's services, areas and professionals, book on their own and get an automatic confirmation. The full scope and the sprint plan are in [docs/SCOPE.md](docs/SCOPE.md).

## Current state

The project is complete: all six sprints of the plan are done. The history of each sprint is in [CHANGELOG.md](CHANGELOG.md).

| Sprint | What it added |
|---|---|
| S1 | Home page, login and logout |
| S2 | Customer and staff sign-up, roles (customer, professional, admin), staff approval, role dashboards |
| S3 | Services catalog and search, working hours, free slots, booking by professional or by time, cancellation |
| S4 | Booking history, no-shows, notifications and reminders, calendar files, WhatsApp, walk-in bookings, reports, JSON API |
| S5 | Security (CSRF, login limit, password reset, secure cookies and headers), error pages, My account, People page, refactoring, 131 tests |
| S6 | Final documentation: [architecture](docs/ARCHITECTURE.md), [user guide](docs/USER_GUIDE.md), [presentation and demo script](docs/PRESENTATION.md) |

**Sprint 5: testing and security**
- **CSRF protection:** every form carries a secret token tied to the session, and a form sent without it is refused. API calls that change data must be sent as JSON, which another site cannot fake from a browser.
- **Login limit:** after 5 wrong passwords for the same email, logins for that email are paused for 15 minutes (on the site and on the API).
- **Password reset:** "Forgot your password?" on the login page emails a link that works once and for 1 hour. The answer is the same whether the email exists or not. Customers who booked at the salon without an email get the link from the admin (People page), who can send it by WhatsApp.
- **Stronger passwords:** at least 8 characters with letters and numbers.
- **Cookies and headers:** session cookies are `HttpOnly` and `SameSite=Lax` (and `Secure` with `TBS_HTTPS=1`). Every page sends `X-Content-Type-Options`, `X-Frame-Options` and `Referrer-Policy`. The app warns at start-up if the default secret key is used in production.
- **Error pages:** friendly pages for 400, 403, 404, 405, 429 and 500, and JSON errors under `/api`.
- **Missing pages added:** *My account* (everyone edits their details and changes password, staff also edit job title and bio), *People* for the admin (team and customer list with search, deactivate or reactivate a professional who left or is on leave, password links), and a notice on the staff dashboard when their profile is inactive.
- **Refactoring:** the admin code was split by subject (team, catalog, bookings, reports), validation of passwords was moved to one function, email sending was separated from the inbox, and the test helpers were shared in `tests/conftest.py`.

**Sprint 3 details**
- **Services catalog:** 25 services in 5 areas (Hair, Barber, Nails, Facial aesthetics, Massage), each with duration and price. The admin adds, edits and deactivates services at `/admin/services`.
- **Search:** customers type what they want ("haircut", "corte", "unhas", "massagem"...). It ignores accents and capital letters, understands Portuguese terms and plurals, and fixes small typos ("masage" → *Did you mean massage?*). When the salon does not offer something, it says so and shows related services or the full menu.
- **Two ways to book:**
  1. *Choose the professional:* see everyone who performs the service, pick one and see their free times day by day.
  2. *Choose the time:* pick a day and a time and see which professionals are free then.
- **Automatic confirmation:** the booking is confirmed on the spot with a booking code.
- **Staff availability** (`/dashboard/staff/availability`): weekly working hours with up to two periods per day (lunch break), the services they perform, and days off or blocked times.
- **My schedule** for staff (customers per day, mark as done, cancel) and **My bookings** for customers (cancel up to 2 hours before).
- **Admin bookings** page with every booking of a day.

### Booking rules

All rules live in `app/scheduling.py` and are covered by tests.

| Rule | Value (in `app/config.py`) |
|---|---|
| Start times offered every | 30 minutes |
| A service must fit inside a working period | e.g. a 60 min service cannot start at 11:30 if lunch is at 12:00 |
| No double booking | a professional's appointments and blocked times never overlap |
| A customer cannot have two bookings at the same time | |
| Minimum notice | 1 hour |
| How far ahead | 30 days |
| Customer cancellation | up to 2 hours before (staff and admin can cancel any time) |
| Mark as done | only after the appointment has started |
| Who appears to customers | approved, active staff who perform the service and have working hours |

New staff start with the services of their area and Monday to Saturday, 09:00–12:00 and 13:00–18:00. They can change both on the Availability page.

## How to run

Requires Python 3.10 or newer.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app seed --demo
flask --app app run --debug
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app seed --demo
flask --app app run --debug
```

Open http://127.0.0.1:5000. Tables are created automatically on the first run and the database lives in `instance/the_best_schedule.db`.

> **Upgrading from an earlier version?** The tables changed again in Sprint 5 (new `login_attempts` table), so recreate the database once with
> `flask --app app seed --demo --reset` (it asks for confirmation and deletes all existing data).

### The seed command

- `flask --app app seed` creates the areas, the services catalog and the admin account. Running it again is safe.
- `flask --app app seed --demo` also creates six professionals with working hours, two customers, four weeks of past bookings (for the reports) and a few bookings on the next working day.
- `flask --app app seed --reset` deletes everything and starts over (asks first).

| Role | Email | Password |
|---|---|---|
| Admin | `admin@thebestschedule.com` | `admin123` |
| Barber | `carlos@thebestschedule.com`, `bruno@thebestschedule.com` | `staff123` |
| Hairdresser | `fernanda@thebestschedule.com` | `staff123` |
| Manicurist | `ana@thebestschedule.com` | `staff123` |
| Esthetician | `marina@thebestschedule.com` | `staff123` |
| Massage therapist | `lucas@thebestschedule.com` | `staff123` |
| Customer | `julia@example.com`, `joao@example.com` | `customer123` |

The demo accounts are only created with `--demo`. Admin credentials can be changed with `TBS_ADMIN_EMAIL` and `TBS_ADMIN_PASSWORD`.

The app uses the computer's local time for the schedule.

### Reminders

`flask --app app send-reminders` notifies every customer with a confirmed booking tomorrow. Each booking is reminded only once, so it is safe to schedule it daily (Windows Task Scheduler or `cron`).

### Email (optional)

Without configuration, messages only go to the in-app inbox. To also send emails, set:

| Variable | Example |
|---|---|
| `TBS_MAIL_SERVER` | `smtp.gmail.com` |
| `TBS_MAIL_PORT` | `587` |
| `TBS_MAIL_USE_TLS` | `1` |
| `TBS_MAIL_USERNAME` / `TBS_MAIL_PASSWORD` | your SMTP login (for Gmail, an app password) |
| `TBS_MAIL_SENDER` | `The Best Schedule <you@gmail.com>` |

If the mail server fails, the booking still works and the message stays in the inbox.

### Tests

```bash
pytest
```

131 tests cover sign-up, access control, free slots, conflicts, cancellation, search, the booking pages, staff availability, the admin pages, history, notifications (with a fake mail server), reminders, walk-in bookings, reports, the API, and the Sprint 5 security features (CSRF, login limit, password reset, headers, error pages). They run on a frozen clock, so they give the same result on any day. Run `pytest -q` for a short summary or `pytest tests/test_security.py` for one file.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `TBS_SECRET_KEY` | development key | Signs the session cookie (change it in production) |
| `TBS_DATABASE_URL` | `sqlite:///the_best_schedule.db` | Database connection |
| `TBS_ADMIN_EMAIL` | `admin@thebestschedule.com` | Admin created by `seed` |
| `TBS_ADMIN_PASSWORD` | `admin123` | Admin password |
| `TBS_HTTPS` | off | Set to `1` when the site runs on HTTPS, so cookies are only sent over HTTPS |

## Routes

| Method | Route | Description | Access |
|---|---|---|---|
| GET | `/` | Home page with search | public |
| GET, POST | `/login` · `/logout` | Log in / out | public / logged in |
| GET | `/register` | Choose account type | public |
| GET, POST | `/register/customer` · `/register/staff` | Sign-up | public |
| GET, POST | `/forgot-password` · `/reset-password/<token>` | Ask for a reset link / choose a new password | public |
| GET, POST | `/account` · POST `/account/password` | My details / change password | logged in |
| GET | `/book/?q=&area=` | Services catalog and search | public |
| GET | `/book/<service>` | Choose "by professional" or "by time" | public |
| GET | `/book/<service>/professional[/<pro>]?day=` | Professionals, then their free times | public |
| GET | `/book/<service>/time?day=&slot=` | Free times, then who is free | public |
| GET, POST | `/book/confirm` | Review and confirm | customer |
| GET | `/book/confirmed/<code>` | Confirmation page | customer (owner) |
| GET | `/dashboard/customer` | My bookings | customer |
| GET | `/dashboard/staff` | My schedule | professional |
| GET | `/dashboard/staff/availability` | Hours, services, days off | professional |
| POST | `/dashboard/staff/hours` · `/services` · `/blocks` · `/blocks/<id>/delete` | Save availability | professional |
| GET | `/dashboard/appointments/<id>` | Booking details and history | customer, professional or admin involved |
| GET | `/dashboard/appointments/<id>/calendar.ics` | Calendar file | same |
| POST | `/dashboard/appointments/<id>/cancel` · `/complete` · `/no-show` | Cancel / mark done / no-show | owner, staff or admin |
| GET | `/dashboard/notifications` | Inbox | logged in |
| GET | `/admin/` | Overview and staff approvals | admin |
| GET | `/admin/bookings?day=` | All bookings of a day | admin |
| GET, POST | `/admin/bookings/new` · `/admin/bookings/new/confirm` | Book for a walk-in or phone customer | admin |
| GET | `/admin/reports?start=&end=` · `/admin/reports/bookings.csv` | Reports and CSV | admin |
| GET | `/admin/services` | Services catalog | admin |
| GET, POST | `/admin/services/new` · `/admin/services/<id>/edit` | Create / edit service | admin |
| POST | `/admin/staff/<id>/approve` · `/reject` | Staff approval | admin |
| GET | `/admin/people?q=` | Team and customers | admin |
| POST | `/admin/staff/<id>/active` | Deactivate / reactivate a professional | admin |
| POST | `/admin/people/<id>/reset-link` | Password link for a person | admin |

## JSON API

All answers are JSON. Errors look like `{"error": "message", "status": 409}`. Requests that change data (POST, PATCH) must send a JSON body with `Content-Type: application/json`; this is part of the CSRF protection. The API uses the same login session (cookie) as the site, so log in first with `/api/auth/login`.

| Method | Route | Body / query | Access |
|---|---|---|---|
| POST | `/api/auth/register` | `{"name", "email", "password", "phone"}` | public |
| POST | `/api/auth/login` · `/api/auth/logout` | `{"email", "password"}` | public / logged in |
| GET | `/api/me` | | logged in |
| GET | `/api/areas` | | public |
| GET | `/api/services` | `?q=corte&area_id=1` (search, with suggestions) | public |
| GET | `/api/professionals` | `?service_id=1` | public |
| GET | `/api/professionals/<id>/slots` | `?service_id=1&date=2026-12-01` | public |
| GET | `/api/slots` | `?service_id=1&date=2026-12-01` (who is free at each time) | public |
| GET | `/api/appointments` | `?date=2026-12-01` (own bookings, own schedule, or all for admin) | logged in |
| POST | `/api/appointments` | `{"service_id", "professional_id", "starts_at": "2026-12-01T10:00"}` | customer |
| GET | `/api/appointments/<id>` | | people involved |
| PATCH | `/api/appointments/<id>/cancel` | `{"reason": "..."}` | people involved |
| PATCH | `/api/appointments/<id>/status` | `{"status": "completed" \| "no_show"}` | professional or admin |

Example with `curl`:

```bash
curl -c cookies.txt -H "Content-Type: application/json" \
     -d '{"email": "julia@example.com", "password": "customer123"}' http://127.0.0.1:5000/api/auth/login
curl -b cookies.txt "http://127.0.0.1:5000/api/slots?service_id=7&date=2026-12-01"
```

## Project structure

```
the-best-schedule/
├── app/
│   ├── __init__.py      # create_app
│   ├── access.py        # role_required decorator
│   ├── security.py      # CSRF, login limit, reset tokens, security headers
│   ├── errors.py        # error pages and JSON errors
│   ├── catalog_data.py  # starting services, default hours, demo team
│   ├── commands.py      # `flask seed`, `flask send-reminders`
│   ├── formatting.py    # R$ prices and template filters
│   ├── integrations.py  # calendar files and WhatsApp links
│   ├── notifications.py # inbox messages and emails
│   ├── reports.py       # numbers for the reports page
│   ├── scheduling.py    # booking rules: free slots, conflicts, cancel
│   ├── search.py        # service search
│   ├── config.py        # settings and environment variables
│   ├── extensions.py    # SQLAlchemy and LoginManager
│   ├── models/          # User, Area, Service, Professional, WorkingHours, TimeBlock,
│   │                    # Appointment, StatusChange, Notification
│   ├── main/            # public pages
│   ├── booking/         # booking flow
│   ├── dashboard/       # my bookings, my schedule, availability
│   ├── auth/            # login, sign-up, password reset, my account
│   ├── admin/           # views (team, people), catalog, bookings (walk-ins), reporting
│   ├── api/             # JSON API
│   ├── templates/       # HTML (Jinja2)
│   └── static/          # CSS
├── docs/             # SCOPE, ARCHITECTURE, USER_GUIDE, PRESENTATION
├── CHANGELOG.md
├── tests/
├── requirements.txt
└── run.py
```
