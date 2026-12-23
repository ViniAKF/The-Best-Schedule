import secrets

from app.extensions import db
from app.models._time import utcnow


def _new_code():
    return secrets.token_hex(3).upper()


class Appointment(db.Model):
    """A time slot booked by a customer for one service with one professional."""

    __tablename__ = "appointments"

    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"
    STATUS_COMPLETED = "completed"
    STATUS_NO_SHOW = "no_show"  # the customer did not come
    STATUSES = (STATUS_PENDING, STATUS_CONFIRMED, STATUS_CANCELLED, STATUS_COMPLETED, STATUS_NO_SHOW)
    # Statuses that occupy the professional's time
    BUSY_STATUSES = (STATUS_PENDING, STATUS_CONFIRMED, STATUS_COMPLETED, STATUS_NO_SHOW)
    STATUS_LABELS = {
        STATUS_PENDING: "pending",
        STATUS_CONFIRMED: "confirmed",
        STATUS_CANCELLED: "cancelled",
        STATUS_COMPLETED: "done",
        STATUS_NO_SHOW: "no-show",
    }

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(12), unique=True, nullable=False, default=_new_code)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey("professionals.id"), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey("services.id"), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    ends_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default=STATUS_CONFIRMED)
    price = db.Column(db.Numeric(8, 2), nullable=False)  # price at booking time
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    cancelled_at = db.Column(db.DateTime(timezone=True))
    # Who made the booking: the customer online, or the admin for a walk-in / phone call
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    reminder_sent_at = db.Column(db.DateTime(timezone=True))

    customer = db.relationship("User", back_populates="appointments", foreign_keys=[customer_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    history = db.relationship(
        "StatusChange", back_populates="appointment", order_by="StatusChange.id",
        cascade="all, delete-orphan",
    )
    professional = db.relationship("Professional", back_populates="appointments")
    service = db.relationship("Service")

    @property
    def is_active(self):
        return self.status in (self.STATUS_PENDING, self.STATUS_CONFIRMED)

    @property
    def status_label(self):
        return self.STATUS_LABELS.get(self.status, self.status)

    @property
    def booked_by_staff(self):
        return self.created_by_id is not None and self.created_by_id != self.customer_id

    def __repr__(self):
        return f"<Appointment {self.code} {self.starts_at:%Y-%m-%d %H:%M} {self.status}>"


class StatusChange(db.Model):
    """One line of an appointment's history: who changed the status, when and why."""

    __tablename__ = "status_history"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"), nullable=False, index=True)
    from_status = db.Column(db.String(20))  # empty when the booking was created
    to_status = db.Column(db.String(20), nullable=False)
    changed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    note = db.Column(db.String(255), nullable=False, default="")
    changed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    appointment = db.relationship("Appointment", back_populates="history")
    changed_by = db.relationship("User")

    @property
    def to_label(self):
        return Appointment.STATUS_LABELS.get(self.to_status, self.to_status)
