from app.extensions import db
from app.models._time import utcnow


class Appointment(db.Model):
    """A time slot booked by a customer with a specific professional.

    Booking itself arrives in Sprint 3; for now the model already feeds the
    customer's "My bookings" page and the professional's "My schedule" page.
    """

    __tablename__ = "appointments"

    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"
    STATUS_COMPLETED = "completed"
    STATUSES = (STATUS_PENDING, STATUS_CONFIRMED, STATUS_CANCELLED, STATUS_COMPLETED)

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey("professionals.id"), nullable=False)
    service_name = db.Column(db.String(120), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDING)
    notes = db.Column(db.String(255), nullable=False, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    customer = db.relationship("User", back_populates="appointments")
    professional = db.relationship("Professional", back_populates="appointments")

    def __repr__(self):
        return f"<Appointment {self.id} {self.starts_at:%Y-%m-%d %H:%M} {self.status}>"
