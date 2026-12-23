# The Best Schedule

Web back end for **online booking at beauty and aesthetics salons**, built with Python, Flask, Flask-Login, SQLAlchemy and SQLite.

The goal is to replace manual booking (WhatsApp and phone calls) with a system where customers see the salon's services, areas and professionals, book on their own and get an automatic confirmation. The full scope and the sprint plan are in [docs/SCOPE.md](docs/SCOPE.md).

## Current state

**Sprint 1:** home page, login and logout.

**Sprint 2:** customer and staff sign-up, roles (customer, professional, admin), staff approval, role dashboards.

**Sprint 3:** services, schedules and booking (details below).

**Sprint 4 (this version): expansion and integration**
- **Booking history:** every status change (booked, cancelled, done, no-show) is saved with who made it, when and why, and shown on each booking's page.
- **No-shows:** the professional or the admin can mark a customer as absent once the appointment has started. It counts in the reports.
- **Automatic messages:** confirmations go to the customer and the professional, cancellations to the other side, staff approval to the new employee, and a reminder the day before (`flask --app app send-reminders`, run once a day). Everything appears in the user's **Inbox**, and is also emailed when an SMTP server is configured.
- **Calendar and WhatsApp:** each booking can be downloaded as an `.ics` file (Google Calendar, Outlook, phone) and shared on WhatsApp. Staff get a WhatsApp button to message the customer.
- **Bookings at the salon:** the admin books for customers who call or walk in (`/admin/bookings/new`), for an existing customer or a new one with just name and phone. The 1-hour online notice does not apply here.
- **Reports** (`/admin/reports`): bookings, revenue, cancellation and no-show rates, most booked services, busiest weekdays and each professional's occupancy for any period, plus a CSV download.
- **JSON API** (`/api/...`) with the same rules as the site, ready for a mobile app. See [API](#json-api) below.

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

> **Upgrading from an earlier version?** The tables changed again in Sprint 4, so recreate the database once with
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

101 tests cover sign-up, access control, free slots, conflicts, cancellation, search, the booking pages, staff availability, the admin pages, history, notifications (with a fake mail server), reminders, walk-in bookings, reports and the API. They run on a frozen clock, so they give the same result on any day.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `TBS_SECRET_KEY` | development key | Signs the session cookie (change it in production) |
| `TBS_DATABASE_URL` | `sqlite:///the_best_schedule.db` | Database connection |
| `TBS_ADMIN_EMAIL` | `admin@thebestschedule.com` | Admin created by `seed` |
| `TBS_ADMIN_PASSWORD` | `admin123` | Admin password |

## Routes

| Method | Route | Description | Access |
|---|---|---|---|
| GET | `/` | Home page with search | public |
| GET, POST | `/login` · `/logout` | Log in / out | public / logged in |
| GET | `/register` | Choose account type | public |
| GET, POST | `/register/customer` · `/register/staff` | Sign-up | public |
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

## JSON API

All answers are JSON. Errors look like `{"error": "message", "status": 409}`. The API uses the same login session (cookie) as the site, so log in first with `/api/auth/login`.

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
│   ├── auth/            # login, logout, sign-up and form validation
│   ├── booking/         # booking flow
│   ├── dashboard/       # my bookings, my schedule, availability
│   ├── admin/           # overview, staff approval, services, bookings, walk-ins, reports
│   ├── api/             # JSON API
│   ├── templates/       # HTML (Jinja2)
│   └── static/          # CSS
├── docs/SCOPE.md
├── tests/
├── requirements.txt
└── run.py
```
