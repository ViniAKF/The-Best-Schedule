# Architecture

## Overview

The Best Schedule is a server-rendered Flask application. The browser asks for a page, Flask runs the view, the view uses the models and the booking rules, and a Jinja2 template returns the HTML. The JSON API uses the same rules and returns JSON instead of HTML.

```
Browser / mobile app
        │  HTTP (HTML forms or JSON)
        ▼
Flask app (create_app)
  ├── security.py   CSRF check, login limit, headers   (runs on every request)
  ├── blueprints    main · auth · booking · dashboard · admin · api
  │       │
  │       ├── scheduling.py     booking rules (free slots, conflicts, cancel, status)
  │       ├── search.py         service search and suggestions
  │       ├── notifications.py  inbox + email
  │       ├── integrations.py   .ics files, WhatsApp links
  │       └── reports.py        numbers for the reports page
  ├── models/       SQLAlchemy classes
  └── errors.py     error pages and JSON errors
        │
        ▼
SQLite database (instance/the_best_schedule.db)
```

## Main decisions

| Decision | Why |
|---|---|
| Flask with blueprints | Small, easy to learn, and each part of the system (auth, booking, admin...) lives in its own package. |
| App factory (`create_app`) | Tests create a fresh app with an in-memory database for every test. |
| SQLite + SQLAlchemy | No server to install. SQLAlchemy lets the project move to PostgreSQL by changing `TBS_DATABASE_URL`. |
| All booking rules in `scheduling.py` | The website, the admin walk-in page and the API all call the same functions, so a rule cannot differ between them. |
| `scheduling.now()` instead of `datetime.now()` | Tests freeze the clock, so results never depend on the day the tests run. |
| Price copied into the appointment | Changing a service price later does not change past bookings or reports. |
| Status history table | Every change has who, when and why, which supports the reports and settles disputes. |
| Staff approval and `active` flag | Nobody can pose as an employee, and someone who left can be hidden without deleting their history. |
| Inbox first, email optional | The system works without a mail server; email is an extra channel and its failure never breaks a booking. |
| Session-cookie API with JSON-only writes | The API reuses the login and the same rules; requiring JSON blocks cross-site form attacks. |

## Booking flow

1. The customer picks a service (catalog or search).
2. `free_slots(professional, service, day)` builds the start times: inside the professional's working periods, every 30 minutes, where the whole service fits, minus existing appointments and blocked times, respecting the minimum notice and the 30-day limit.
3. `book()` checks everything again inside the same transaction (someone else may have booked in between), creates the appointment as confirmed, writes the first status history line and sends the notifications.
4. `cancel()`, `complete()` and `mark_no_show()` change the status, write history and notify.

## Security

| Threat | Protection |
|---|---|
| Stolen passwords in the database | Passwords stored as salted hashes (Werkzeug). |
| Guessing passwords | Login limit per email; minimum strength rule. |
| Cross-site request forgery | Token on every form, JSON-only API writes, `SameSite=Lax` cookies. |
| Reading pages of another role | `role_required` decorator and ownership checks on each booking. |
| Fake staff accounts | Admin approval. |
| Password reset abuse | Signed token, valid 1 hour, invalid after the password changes; same answer for unknown emails. |
| Clickjacking and content sniffing | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`. |
| Cookie theft by scripts | `HttpOnly` cookies; `Secure` with HTTPS. |
| Template injection / XSS | Jinja2 escapes every value by default. |
| SQL injection | All queries go through SQLAlchemy with parameters. |

## Tests

`tests/` has one file per area. `conftest.py` creates the app, seeds the catalog, adds two customers and two professionals, freezes the clock on Monday 7 January 2030 at 08:00, and provides a fake mail server. 131 tests run in about a minute.

## Possible next steps

- Deploy on a server with PostgreSQL and HTTPS.
- WhatsApp Business API for automatic messages (today the links open WhatsApp with the text ready).
- Online payment of a deposit to reduce no-shows.
- A mobile app on top of the existing JSON API.
