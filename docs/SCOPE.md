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
| Professional | Self sign-up at `/register/staff`, then approved by an admin | See own schedule and the customers booked; later, manage working hours |
| Admin | `flask seed` | Approve staff, manage catalog, schedule, blocks and all bookings |

Staff sign-up needs approval so that nobody can pose as a salon employee and appear to customers.

## Data model

Already implemented:

| Table | Main fields |
|---|---|
| `users` | id, name, email, phone, password_hash, role (customer/professional/admin), created_at |
| `areas` | id, name, description |
| `professionals` | id, user_id, area_id, job_title, bio, approved, active |
| `appointments` | id, customer_id, professional_id, service_name, starts_at, ends_at, status, notes, created_at |

Planned:

| Table | Main fields |
|---|---|
| `services` | id, area_id, name, duration_min, price |
| `professional_services` | professional_id, service_id |
| `working_hours` | id, professional_id, weekday, start, end |
| `time_blocks` | id, professional_id, starts_at, ends_at, reason |
| `status_history` | id, appointment_id, from_status, to_status, changed_at |

Appointment statuses: `pending`, `confirmed`, `cancelled`, `completed`. When `services` exists, `appointments.service_name` becomes a `service_id` foreign key.

## Schedule

| Month | Sprint | Focus | Delivery |
|---|---|---|---|
| 1 | S1 | Project kick-off | Understand the problem, gather requirements, set up the environment. Home page and login. |
| 1 | S2 | Basic features | Customer and staff sign-up, roles and access control, staff approval, areas, role dashboards. Services catalog. |
| 2 | S3 | Remaining features | Working hours, free slots, booking with a chosen professional, cancellation, conflict rule. |
| 2 | S4 | Expansion and integration | Time blocks, automatic confirmation, status history, admin schedule management. |
| 3 | S5 | Testing | Tests for the business rules, security review and refactoring. |
| 3 | S6 | Results | Final documentation, adjustments and presentation. |
