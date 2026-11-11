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
    STATUSES = (STATUS_PENDING, STATUS_CONFIRMED, STATUS_CANCELLED, STATUS_COMPLETED)
    # Statuses that occupy the professional's time
    BUSY_STATUSES = (STATUS_PENDING, STATUS_CONFIRMED, STATUS_COMPLETED)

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

    customer = db.relationship("User", back_populates="appointments")
    professional = db.relationship("Professional", back_populates="appointments")
    service = db.relationship("Service")

    @property
    def is_active(self):
        return self.status in (self.STATUS_PENDING, self.STATUS_CONFIRMED)

    def __repr__(self):
        return f"<Appointment {self.code} {self.starts_at:%Y-%m-%d %H:%M} {self.status}>"
