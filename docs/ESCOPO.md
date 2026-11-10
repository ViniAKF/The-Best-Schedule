# The Best Schedule: Project Scope

## Problem

The salon schedules clients manually, via WhatsApp or by phone. This leads to conflicting appointments, extra work to confirm and reschedule appointments, and no managerial overview of the schedule.

## Objective

Build a web back-end where clients can:

- view services, available professionals, and salon areas (hair, facials, manicures, massages, etc.);
- book appointments on their own;
- receive automatic confirmations.

And where management can control the schedule, block times, and handle cancellations.

## Skills to Demonstrate

- Complete web application with authentication and access control.
- Scheduling with availability rules.
- Relational database modeling.
- Business rules: cancellation, time slot blocking, and confirmation.
- Organized, documented, and versioned code.
- Technical growth throughout the residency.

## Tech Stack

Python, Flask, Flask-Login, Flask-SQLAlchemy, SQLite, Jinja2, and pytest. Version control with Git.

## Access Profiles

| Profile | Can |
|---|---|
| Visitor | View the home page, services, and professionals |
| Client | Schedule, view, and cancel their own appointments |
| Admin | Manage the catalog, calendar, time blocks, and all appointments |

## Planned Data Model

| Entity | Main Fields |
|---|---|
| `accounts` | id, name, email, password_hash, role (customer/admin), created_on |
| `areas` | id, name, description |
| `services` | id, area_id, name, duration_min, price |
| `professionals` | id, name, active |
| `professionals_services` | professional_id, service_id |
| `shifts` | id, professional_id, day_of_week, start, end |
| `blocked_shifts` | id, professional_id, start, end, reason |
| `appointments` | id, account_id, professional_id, service_id, start, end, status, created_on |
| `status_history` | id, appointment_id, from, to, recorded_on |

Appointment statuses: `pending`, `confirmed`, `canceled`, `completed`.

## Schedule

| Month | Sprint | Focus | Delivery |
|---|---|---|---|
| 1 | S1 | Project kickoff | Understand the problem, gather requirements, and set up the environment. Home page and login. |
| 1 | S2 | Basic features | Customer registration, area templates, services and professionals, catalog on the home page. |
| 2 | S3 | Additional features | Shifts, available times, creating and canceling appointments, conflict rules. |
| 2 | S4 | Expansion and integration | Blocking, automatic confirmation, status history, admin dashboard. |
| 3 | S5 | Testing | Testing of business rules, security review, and refactoring. |
| 3 | S6 | Results | Final documentation, adjustments, and presentation. |
