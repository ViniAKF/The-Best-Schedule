from datetime import time

from app.extensions import db


class WorkingHours(db.Model):
    """A period a professional works on a weekday (0 = Monday ... 6 = Sunday).

    A day can have several periods, e.g. 09:00-12:00 and 13:00-18:00 for a lunch break.
    """

    __tablename__ = "working_hours"

    WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

    id = db.Column(db.Integer, primary_key=True)
    professional_id = db.Column(db.Integer, db.ForeignKey("professionals.id"), nullable=False)
    weekday = db.Column(db.Integer, nullable=False)
    start = db.Column(db.Time, nullable=False)
    end = db.Column(db.Time, nullable=False)

    professional = db.relationship("Professional", back_populates="working_hours")

    __table_args__ = (
        db.CheckConstraint("weekday BETWEEN 0 AND 6", name="ck_weekday"),
        db.CheckConstraint("start < \"end\"", name="ck_start_before_end"),
    )

    @property
    def weekday_name(self):
        return self.WEEKDAYS[self.weekday]


class TimeBlock(db.Model):
    """Time a professional is unavailable: day off, doctor, training..."""

    __tablename__ = "time_blocks"

    id = db.Column(db.Integer, primary_key=True)
    professional_id = db.Column(db.Integer, db.ForeignKey("professionals.id"), nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime, nullable=False)
    reason = db.Column(db.String(120), nullable=False, default="")

    professional = db.relationship("Professional", back_populates="time_blocks")


def default_working_hours():
    """Monday to Saturday, 09:00-12:00 and 13:00-18:00."""
    from app.catalog_data import DEFAULT_HOURS

    return [
        WorkingHours(weekday=day, start=time.fromisoformat(start), end=time.fromisoformat(end))
        for day, start, end in DEFAULT_HOURS
    ]
