# The Best Schedule: project scope

## Problem

The salon books customers by hand, over WhatsApp or phone. That leads to clashing appointments, rework to confirm and reschedule, and no management view of the schedule.

## Goal

Build a web back end where customers can:

- browse services, available professionals and salon areas (hair, facial aesthetics, nails, massage, barber, ...);
- book on their own, choosing the professional they prefer;
- receive automatic confirmations.

Where professionals can:

- see their own schedule: which customer comes at what time and for which service.

And where the administration controls the team, the schedule, time blocks and cancellations.

## Skills to demonstrate

- A complete web application with authentication and access control.
- Booking with availability rules.
- Relational database modeling.
- Business rules: cancellation, time blocks and confirmation.
- Organized, documented and version-controlled code.
- Technical growth throughout the residency.

## Stack

Python, Flask, Flask-Login, Flask-SQLAlchemy, SQLite, Jinja2 and pytest. Version control with Git.

## Roles

| Role | How the account is created | Can |
|---|---|---|
| Visitor | | See the home page, areas and team |
| Customer | Self sign-up at `/register/customer` | Book with a chosen professional, see and cancel own bookings |
| Professional | Self sign-up at `/register/staff`, then approved by an admin | See own schedule and customers booked, set working hours, services and days off, cancel or mark bookings as done |
| Admin | `flask seed` | Approve staff, manage catalog, schedule, blocks and all bookings |

Staff sign-up needs approval so that nobody can pose as a salon employee and appear to customers.

## Data model

| Table | Main fields | Since |
|---|---|---|
| `users` | id, name, email, phone, password_hash, role (customer/professional/admin), created_at | S1 |
| `areas` | id, name, description | S2 |
| `professionals` | id, user_id, area_id, job_title, bio, approved, active | S2 |
| `services` | id, area_id, name, description, duration_min, price, keywords, active | S3 |
| `professional_services` | professional_id, service_id | S3 |
| `working_hours` | id, professional_id, weekday, start, end | S3 |
| `time_blocks` | id, professional_id, starts_at, ends_at, reason | S3 |
| `appointments` | id, code, customer_id, professional_id, service_id, starts_at, ends_at, status, price, notes, created_at, cancelled_at | S2, S3 |
| `status_history` | id, appointment_id, from_status, to_status, changed_at | planned (S4) |

Appointment statuses: `pending`, `confirmed`, `cancelled`, `completed`. Online bookings are confirmed immediately. The price is copied into the appointment so later price changes do not alter past bookings.

## Services offered

| Area | Services |
|---|---|
| Hair | Women's haircut, Blow-dry, Hair coloring, Highlights, Hydration treatment, Keratin straightening |
| Barber | Men's haircut, Beard trim, Haircut and beard, Hot towel shave, Kids' haircut |
| Nails | Manicure, Pedicure, Manicure and pedicure, Gel nails, Nail art |
| Facial aesthetics | Skin cleansing, Eyebrow design, Eyebrow tinting, Eyelash extension, Facial hydration |
| Massage | Relaxing massage, Lymphatic drainage, Shaping massage, Hot stone massage |

Durations and prices are in `app/catalog_data.py` and can be changed by the admin.

## Schedule

| Month | Sprint | Focus | Delivery |
|---|---|---|---|
| 1 | S1 | Project kick-off | Understand the problem, gather requirements, set up the environment. Home page and login. |
| 1 | S2 | Basic features | Customer and staff sign-up, roles and access control, staff approval, areas, role dashboards. |
| 2 | S3 | Remaining features | Services catalog and search, working hours, time blocks, free slots, booking by professional or by time, automatic confirmation, cancellation, conflict rules. |
| 2 | S4 | Expansion and integration | Status history, email or WhatsApp confirmations, admin booking on behalf of walk-in customers, reports. |
| 3 | S5 | Testing | Tests for the business rules, security review and refactoring. |
| 3 | S6 | Results | Final documentation, adjustments and presentation. |
