"""Business rules for availability and bookings (clock frozen at Monday 2030-01-07 08:00)."""
from datetime import date, datetime, time

import pytest

from app import scheduling
from app.extensions import db
from app.models import Appointment, TimeBlock
from tests.conftest import make_professional, service

MONDAY = date(2030, 1, 7)
SUNDAY = date(2030, 1, 13)


def at(hour, minute=0, day=MONDAY):
    return datetime.combine(day, time(hour, minute))


def test_slots_follow_working_hours_and_lunch_break(people):
    slots = scheduling.free_slots(people.pedro, service("Men's haircut"), MONDAY)
    assert slots[0] == at(9) and slots[-1] == at(17, 30)
    assert at(12) not in slots and at(12, 30) not in slots  # lunch
    assert len(slots) == 16  # 6 in the morning (09:00-11:30) + 10 in the afternoon (13:00-17:30)


def test_long_service_must_fit_inside_the_period(people):
    slots = scheduling.free_slots(people.pedro, service("Women's haircut"), MONDAY)  # 60 min
    assert at(11) in slots
    assert at(11, 30) not in slots  # would end 12:30, inside lunch
    assert at(17) in slots and at(17, 30) not in slots


def test_no_slots_on_days_off(people):
    assert scheduling.free_slots(people.pedro, service("Men's haircut"), SUNDAY) == []


def test_no_slots_for_services_the_professional_does_not_offer(people):
    assert scheduling.free_slots(people.bruno, service("Women's haircut"), MONDAY) == []


def test_pending_professional_has_no_slots(app):
    pending = make_professional("Lia", "lia@example.com", "Nails", ["Manicure"], approved=False)
    assert scheduling.free_slots(pending, service("Manicure"), MONDAY) == []


def test_minimum_notice(people, clock):
    clock.set(at(9, 40))
    slots = scheduling.free_slots(people.pedro, service("Men's haircut"), MONDAY)
    assert slots[0] == at(11)  # 10:00 and 10:30 are less than 1 hour away


def test_booking_takes_the_time_of_the_whole_service(people):
    scheduling.book(people.maria, people.pedro, service("Women's haircut"), at(10))
    slots = scheduling.free_slots(people.pedro, service("Men's haircut"), MONDAY)
    assert at(10) not in slots and at(10, 30) not in slots
    assert at(9, 30) in slots and at(11) in slots


def test_booking_is_confirmed_with_price_and_code(people):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9))
    assert appointment.status == Appointment.STATUS_CONFIRMED
    assert appointment.ends_at == at(9, 30)
    assert appointment.price == service("Men's haircut").price
    assert len(appointment.code) == 6


def test_two_customers_cannot_take_the_same_slot(people):
    scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9))
    with pytest.raises(scheduling.BookingError, match="no longer free"):
        scheduling.book(people.joao, people.pedro, service("Men's haircut"), at(9))


def test_customer_cannot_be_in_two_places_at_once(people):
    scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9))
    with pytest.raises(scheduling.BookingError, match="another booking"):
        scheduling.book(people.maria, people.bruno, service("Beard trim"), at(9))


def test_cannot_book_the_past_or_too_far_ahead(people):
    with pytest.raises(scheduling.BookingError):
        scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9, day=date(2030, 1, 5)))
    with pytest.raises(scheduling.BookingError, match="too far"):
        scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9, day=date(2030, 3, 4)))


def test_cannot_book_a_slot_off_the_grid(people):
    with pytest.raises(scheduling.BookingError):
        scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9, 10))


def test_staff_and_admin_cannot_book_as_customers(people):
    with pytest.raises(scheduling.BookingError, match="Only customer"):
        scheduling.book(people.bruno.user, people.pedro, service("Men's haircut"), at(9))


def test_time_block_hides_slots(people):
    people.pedro.time_blocks.append(TimeBlock(starts_at=at(13), ends_at=at(18), reason="Doctor"))
    db.session.commit()
    slots = scheduling.free_slots(people.pedro, service("Men's haircut"), MONDAY)
    assert slots[-1] == at(11, 30)


def test_choose_time_first_lists_every_free_professional(people):
    by_time = scheduling.slots_by_time(service("Men's haircut"), MONDAY)
    assert set(by_time[at(9)]) == {people.pedro, people.bruno}

    scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(9))
    by_time = scheduling.slots_by_time(service("Men's haircut"), MONDAY)
    assert by_time[at(9)] == [people.bruno]


def test_customer_cancels_in_time_and_the_slot_is_free_again(people):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(15))
    scheduling.cancel(appointment, people.maria)
    assert appointment.status == Appointment.STATUS_CANCELLED
    assert at(15) in scheduling.free_slots(people.pedro, service("Men's haircut"), MONDAY)


def test_customer_cannot_cancel_too_late(people, clock):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(10))
    clock.set(at(8, 30))
    with pytest.raises(scheduling.BookingError, match="2 hours"):
        scheduling.cancel(appointment, people.maria)
    # The professional still can
    scheduling.cancel(appointment, people.pedro.user)
    assert appointment.status == Appointment.STATUS_CANCELLED


def test_other_customers_cannot_cancel(people):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(15))
    with pytest.raises(scheduling.BookingError):
        scheduling.cancel(appointment, people.joao)
    with pytest.raises(scheduling.BookingError):
        scheduling.cancel(appointment, people.bruno.user)


def test_professional_marks_done_only_after_it_starts(people, clock):
    appointment = scheduling.book(people.maria, people.pedro, service("Men's haircut"), at(10))
    with pytest.raises(scheduling.BookingError):
        scheduling.complete(appointment, people.pedro.user)
    clock.set(at(10, 15))
    scheduling.complete(appointment, people.pedro.user)
    assert appointment.status == Appointment.STATUS_COMPLETED
