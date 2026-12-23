from app.extensions import db
from app.models._time import utcnow


class Notification(db.Model):
    """A message for one user: booking confirmed, cancelled, reminder, staff approved...

    Every notification appears in the user's inbox. When email is configured it is also sent by email.
    """

    __tablename__ = "notifications"

    KIND_BOOKED = "booked"
    KIND_CANCELLED = "cancelled"
    KIND_REMINDER = "reminder"
    KIND_STATUS = "status"
    KIND_ACCOUNT = "account"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id"))
    kind = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    read_at = db.Column(db.DateTime(timezone=True))
    emailed_at = db.Column(db.DateTime(timezone=True))

    user = db.relationship("User", back_populates="notifications")
    appointment = db.relationship("Appointment")
