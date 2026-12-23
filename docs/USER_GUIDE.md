# User guide

How each person uses The Best Schedule. To try it, run `flask --app app seed --demo` and use the demo accounts listed in the [README](../README.md#the-seed-command).

## Customer

1. **Create an account** at *Sign up → I'm a customer* (name, email, phone, password with at least 8 characters, letters and numbers).
2. **Find a service.** Type what you want on the home page ("corte", "manicure", "massagem"...) or open *Book* and filter by area. If the salon doesn't offer it, the system says so and suggests similar services.
3. **Choose how to book:**
   - *By professional:* pick who you prefer and see their free times day by day.
   - *By time:* pick a day and time and see who is free.
4. **Confirm.** The booking is confirmed at once and you get a booking code, a message in your *Inbox* (and an email if the salon set one up).
5. **Add it to your calendar** with *Add to calendar* (.ics), or share it on WhatsApp.
6. **My bookings** lists what's coming up and your history. You can cancel up to 2 hours before.
7. **My account** (click your name at the top) lets you change your name, phone and password.
8. **Forgot your password?** Use the link on the login page. If you booked at the salon without an email, ask the reception for a password link.

## Professional (barber, hairdresser, manicurist, therapist...)

1. **Sign up** at *Sign up → I work at the salon*, choosing your area and job title. You will see a notice until the admin approves your profile.
2. **Set your availability** at *Hours, services and days off*: working hours for each weekday (two periods allow a lunch break), the services you perform, and days off or blocked times (doctor, course...).
3. **My schedule** shows your customers day by day: who comes, at what time and for which service, with a WhatsApp button to message them.
4. After an appointment starts you can mark it as **done** or as **no-show**. You can also cancel a booking (the customer is notified).
5. **My account** lets you update your job title and short bio, which customers see when choosing a professional.
6. If your profile shows as **inactive**, customers can't book you; talk to the administration.

## Administrator

1. **Admin** page: numbers of the day, pending staff sign-ups to **approve** or **reject**, and the active team.
2. **People:** the whole team and the customer list with search.
   - **Deactivate** a professional who left or is on leave: they disappear for customers but keep their history. The page warns if they still have upcoming bookings, which you can cancel on the *Bookings* page. **Activate** brings them back.
   - **Password link:** creates a one-time link (valid 1 hour) for someone who can't reset the password by email, with a button to send it by WhatsApp.
3. **Services:** add, edit, change prices and durations, or deactivate services.
4. **Bookings:** every booking of a day, and **New booking** for customers who call or walk in (existing customer or a new one with only name and phone).
5. **Reports:** for any period, bookings, revenue, cancellation and no-show rates, top services, busiest weekdays and each professional's occupancy, with CSV download.

## Daily routine for the salon

- Run `flask --app app send-reminders` once a day (Windows Task Scheduler or `cron`) to remind customers of tomorrow's bookings.
- Check *Admin* for new staff sign-ups.
- Mark appointments as done or no-show so the reports stay accurate.
