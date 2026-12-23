# Changelog

What each sprint of the residency delivered.

## S6: Results
- Final documentation: README brought up to date, [architecture](docs/ARCHITECTURE.md), [user guide](docs/USER_GUIDE.md) for each role, [presentation outline and demo script](docs/PRESENTATION.md), this changelog.
- Scope document closed with every sprint marked as done.
- Final check: clean install from the project files, demo data, reminders command and the full test suite.

## S5: Testing and security
- CSRF token on every form; API calls that change data must be JSON.
- Login limit: 5 wrong passwords for an email pause its logins for 15 minutes (site and API). New `login_attempts` table.
- Password reset by email with a one-time link that expires in 1 hour. Without a mail server the link goes to the server log.
- Passwords need at least 8 characters with letters and numbers.
- `HttpOnly` and `SameSite` cookies, `Secure` cookies with `TBS_HTTPS=1`, security headers on every response, start-up warning for the default secret key.
- Error pages for 400, 403, 404, 405, 415, 429 and 500; JSON errors for the API.
- Added the pages that were missing: My account (details and password), People for the admin (team and customers, search, deactivate or reactivate a professional, password links for customers without email), inactive notice on the staff dashboard.
- Refactoring: admin code split into `views`, `catalog`, `bookings` and `reporting`; one password validator; email sending separated from the inbox; shared test helpers.
- 30 new tests (131 in total).

## S4: Expansion and integration
- Status history for every booking, and no-shows.
- Notifications in an in-app inbox, emails when SMTP is configured, daily reminders command.
- Calendar files (.ics) and WhatsApp links.
- Admin bookings for walk-in and phone customers.
- Reports with revenue, cancellation and no-show rates, top services, busiest weekdays, occupancy, and CSV export.
- JSON API for a future mobile app.

## S3: Remaining features
- Catalog of 25 services in 5 areas, managed by the admin.
- Search that understands Portuguese words, plurals and small typos, with suggestions.
- Working hours with a lunch break, services per professional, days off and blocked times.
- Free slot calculation, booking by professional or by time, automatic confirmation with a code.
- Cancellation rules, mark as done, no double booking.

## S2: Basic features
- Customer and staff sign-up, three roles, access control by role.
- Staff approval by the admin before they appear to customers.
- Salon areas and a dashboard for each role.

## S1: Introduction
- Problem study, first requirements and project structure with Flask blueprints.
- Home page, login and logout with hashed passwords.
