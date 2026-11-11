# The Best Schedule

Web back end for **online booking at beauty and aesthetics salons**, built with Python, Flask, Flask-Login, SQLAlchemy and SQLite.

The goal is to replace manual booking (WhatsApp and phone calls) with a system where customers see the salon's services, areas and professionals, book on their own and get an automatic confirmation. The full scope and the sprint plan are in [docs/SCOPE.md](docs/SCOPE.md).

## Current state

**Sprint 1:** home page, login and logout.

**Sprint 2:** customer and staff sign-up, roles (customer, professional, admin), staff approval, role dashboards.

**Sprint 3 (this version): services, schedules and booking**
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

> **Upgrading from an earlier version?** The tables changed, so recreate the database once with
> `flask --app app seed --demo --reset` (it asks for confirmation and deletes all existing data).

### The seed command

- `flask --app app seed` creates the areas, the services catalog and the admin account. Running it again is safe.
- `flask --app app seed --demo` also creates six professionals with working hours, two customers and a few bookings on the next working day.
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

### Tests

```bash
pytest
```

68 tests cover sign-up, access control, free slots, conflicts, cancellation, search, the booking pages, staff availability and the admin pages. They run on a frozen clock, so they give the same result on any day.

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
| POST | `/dashboard/appointments/<id>/cancel` · `/complete` | Cancel / mark done | owner, staff or admin |
| GET | `/admin/` | Overview and staff approvals | admin |
| GET | `/admin/bookings?day=` | All bookings of a day | admin |
| GET | `/admin/services` | Services catalog | admin |
| GET, POST | `/admin/services/new` · `/admin/services/<id>/edit` | Create / edit service | admin |
| POST | `/admin/staff/<id>/approve` · `/reject` | Staff approval | admin |

## Project structure

```
the-best-schedule/
├── app/
│   ├── __init__.py      # create_app
│   ├── access.py        # role_required decorator
│   ├── catalog_data.py  # starting services, default hours, demo team
│   ├── commands.py      # `flask seed`
│   ├── formatting.py    # R$ prices and template filters
│   ├── scheduling.py    # booking rules: free slots, conflicts, cancel
│   ├── search.py        # service search
│   ├── config.py        # settings and environment variables
│   ├── extensions.py    # SQLAlchemy and LoginManager
│   ├── models/          # User, Area, Service, Professional, WorkingHours, TimeBlock, Appointment
│   ├── main/            # public pages
│   ├── auth/            # login, logout, sign-up and form validation
│   ├── booking/         # booking flow
│   ├── dashboard/       # my bookings, my schedule, availability
│   ├── admin/           # overview, staff approval, services, bookings
│   ├── templates/       # HTML (Jinja2)
│   └── static/          # CSS
├── docs/SCOPE.md
├── tests/
├── requirements.txt
└── run.py
```
