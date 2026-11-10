# The Best Schedule

Web back-end for **online scheduling at beauty and spa salons**, built with Python, Flask, Flask-Login, SQLAlchemy, and SQLite.

The goal is to replace manual scheduling (via WhatsApp and phone) with a system where customers can view services, professionals, and salon areas, schedule appointments on their own, and receive automatic confirmation. The complete scope and sprint planning are in [docs/ESCOPO.md](docs/ESCOPO.md).

## Current Status (Sprint 1)

- Home page displaying salon areas and a step-by-step booking guide.
- Login and logout using Flask-Login (hashed passwords).
- Administrator account created via command line.
- Automated tests for the pages and the login process.

## How to run

Requires Python 3.10 or later.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app seed-admin
flask --app app run --debug
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app seed-admin
flask --app app run --debug
```

Open http://127.0.0.1:5000. The tables are created automatically on the first run, and the database is located at `instance/the_best_schedule.db`.

### Administrator Access

The `seed-admin` command creates the following account:

- email: `admin@thebestschedule.com`
- password: `admin123`

To use different values, set the `TBS_ADMIN_EMAIL` and `TBS_ADMIN_PASSWORD` variables before running the command.

### Testing

```bash
pytest
```

## Environment Variables

| Variable | Default | Usage |
|---|---|---|
| `TBS_SECRET_KEY` | development key | Session signing (change in production) |
| `TBS_DATABASE_URL` | `sqlite:///the_best_schedule.db` | Database connection |
| `TBS_ADMIN_EMAIL` | `admin@thebestschedule.com` | Initial administrator email |
| `TBS_ADMIN_PASSWORD` | `admin123` | Initial administrator password |

## Routes

| Method | Route | Description |
|---|---|---|
| GET | `/` | Home page |
| GET, POST | `/login` | Form and authentication |
| POST | `/logout` | Logs out |

## Structure

```
the-best-schedule/
├── app/
│   ├── __init__.py      # create_app and terminal commands
│   ├── config.py        # settings and environment variables
│   ├── extensions.py    # SQLAlchemy and LoginManager
│   ├── models/          # database models (Account)
│   ├── site/            # public pages
│   ├── accounts/          # login and logout
│   ├── templates/       # HTML (Jinja2)
│   └── static/          # CSS
├── docs/SCOPE.md
├── tests/
├── requirements.txt
└── run.py
```
