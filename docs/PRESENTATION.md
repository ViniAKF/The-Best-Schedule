# Presentation outline and demo script

About 15 minutes: 8 minutes of slides and 7 minutes of live demo.

## Slides

1. **The Best Schedule.** Online booking for beauty and aesthetics salons. Name, course, residency.
2. **The problem.** The salon books by WhatsApp and phone: clashing appointments, time spent confirming and rescheduling, no view of the schedule or the numbers.
3. **The goal.** Customers book on their own with the professional they want and get an automatic confirmation; professionals see their schedule; the administration controls team, services, schedule and cancellations.
4. **Technologies.** Python, Flask (blueprints, app factory), Flask-Login, SQLAlchemy with SQLite, Jinja2 with HTML and CSS, pytest, Git.
5. **How it was built: six sprints.** S1 login · S2 roles and sign-up · S3 services, schedules and booking · S4 history, notifications, reports, API · S5 tests and security · S6 documentation.
6. **Data model.** The tables (users, professionals, areas, services, working hours, time blocks, appointments, status history, notifications, login attempts) and how they relate.
7. **The core rule: free slots.** Working periods, 30-minute steps, the whole service must fit, no overlap with other bookings or blocks, minimum notice, 30 days ahead. All in one module used by the site, the admin and the API.
8. **Security.** Hashed passwords, roles, staff approval, CSRF tokens, login limit, password reset with expiring links, secure cookies and headers.
9. **Quality.** 131 automated tests on a frozen clock and a fake mail server; clean install checked from the project files.
10. **Results and next steps.** What the salon gains (fewer clashes, automatic confirmations and reminders, reports). Next: deploy with HTTPS and PostgreSQL, WhatsApp Business API, deposits to reduce no-shows, mobile app on the API.

## Before the demo

```bash
flask --app app seed --demo --reset
flask --app app run
```

Keep three browser windows (or one normal and two private windows) so each role stays logged in.

| Role | Email | Password |
|---|---|---|
| Customer | `julia@example.com` | `customer123` |
| Barber | `carlos@thebestschedule.com` | `staff123` |
| Admin | `admin@thebestschedule.com` | `admin123` |

## Demo script

1. **Home page and search (customer, not logged in).** Search "corte" to show it understands Portuguese, then "masage" to show *Did you mean massage?*, then something the salon doesn't do (e.g. "tattoo") to show the suggestion.
2. **Booking.** Log in as Julia. Choose *Men's haircut → by professional → Carlos*, pick a free time and confirm. Show the booking code, the Inbox message and *Add to calendar*.
3. **Booking by time.** Book another service *by time* to show who is free at a chosen hour. Try to book the same time again to show that taken times are not offered.
4. **Professional.** Log in as Carlos. *My schedule* shows Julia's booking. Open *Hours, services and days off* and block an hour; go back to Julia's window and show that hour is gone.
5. **Cancel.** As Julia, cancel a booking; as Carlos, show the notification in the Inbox and the status history on the booking page.
6. **Admin.** Log in as admin. Show *New booking* for a walk-in customer with only name and phone, the *People* page (deactivate a professional and show they disappear from booking, then activate again), and *Reports* with the CSV download.
7. **Security (quick).** Log out and type a wrong password 5 times to show the login pause. Open a page that doesn't exist to show the error page.
8. **Tests.** In the terminal run `pytest -q` and show *131 passed*.

## Likely questions

- *Why SQLite?* No server to install for the residency; SQLAlchemy lets it move to PostgreSQL by changing one setting.
- *What if two customers book the same time at once?* `book()` checks the slot again before saving, so the second one gets an error and picks another time.
- *How are emails sent?* Through any SMTP server set in the environment variables; without one, messages stay in the in-app Inbox.
- *How do you know it works?* 131 automated tests covering each rule, run on a frozen clock.
