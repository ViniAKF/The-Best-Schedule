# The Best Schedule

Web back end for **online booking at beauty and aesthetics salons**, built with Python, Flask, Flask-Login, SQLAlchemy and SQLite.

The goal is to replace manual booking (WhatsApp and phone calls) with a system where customers see the salon's services, areas and professionals, book on their own and get an automatic confirmation. The full scope and the sprint plan are in [docs/SCOPE.md](docs/SCOPE.md).

## Current state

**Sprint 1**
- Home page with the salon areas, the team and how booking works.
- Login and logout with Flask-Login (hashed passwords).

**Sprint 2 (in progress)**
- Three account types: **customer**, **professional** (salon staff) and **admin**.
- Separate sign-up for customers and for staff. Staff choose their area (Hair, Barber, Nails, ...), job title and a short bio.
- Staff accounts start as *pending*: they only show up to customers after an admin approves them.
- Each role has its own area after login:
  - Customer: **My bookings** (upcoming and past appointments, with the chosen professional).
  - Professional: **My schedule** (upcoming customers grouped by day, with time, service and phone).
  - Admin: overview with numbers, staff sign-ups to approve or reject, and the team list.
- Data model for areas, professionals and appointments, ready for the booking flow in Sprint 3.
- 19 automated tests.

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

> Upgrading from the Sprint 1 version? Delete `instance/the_best_schedule.db` once, because the tables changed.

### The seed command

- `flask --app app seed` creates the salon areas and the admin account.
- `flask --app app seed --demo` also creates sample staff, a customer and a few bookings for tomorrow, so the dashboards have something to show.

| Role | Email | Password |
|---|---|---|
| Admin | `admin@thebestschedule.com` | `admin123` |
| Professional (Barber) | `carlos@thebestschedule.com` | `staff123` |
| Professional (Nails) | `ana@thebestschedule.com` | `staff123` |
| Customer | `julia@example.com` | `customer123` |

The demo accounts are only created with `--demo`. Admin credentials can be changed with `TBS_ADMIN_EMAIL` and `TBS_ADMIN_PASSWORD`.

### Tests

```bash
pytest
```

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
| GET | `/` | Home page | public |
| GET, POST | `/login` | Log in | public |
| POST | `/logout` | Log out | logged in |
| GET | `/register` | Choose account type | public |
| GET, POST | `/register/customer` | Customer sign-up | public |
| GET, POST | `/register/staff` | Staff sign-up (pending approval) | public |
| GET | `/dashboard/` | Redirects to the page of the user's role | logged in |
| GET | `/dashboard/customer` | My bookings | customer |
| GET | `/dashboard/staff` | My schedule | professional |
| GET | `/admin/` | Admin overview and staff approvals | admin |
| POST | `/admin/staff/<id>/approve` | Approve a staff sign-up | admin |
| POST | `/admin/staff/<id>/reject` | Reject a staff sign-up | admin |

## Project structure

```
the-best-schedule/
├── app/
│   ├── __init__.py      # create_app
│   ├── access.py        # role_required decorator
│   ├── commands.py      # `flask seed`
│   ├── config.py        # settings and environment variables
│   ├── extensions.py    # SQLAlchemy and LoginManager
│   ├── models/          # User, Area, Professional, Appointment
│   ├── main/            # public pages
│   ├── auth/            # login, logout, sign-up and form validation
│   ├── dashboard/       # customer and staff areas
│   ├── admin/           # admin overview and staff approval
│   ├── templates/       # HTML (Jinja2)
│   └── static/          # CSS
├── docs/SCOPE.md
├── tests/
├── requirements.txt
└── run.py
```
