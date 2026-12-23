from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from app.models._time import utcnow


class User(UserMixin, db.Model):
    """Anyone who logs in: a customer, a salon professional or the administration."""

    __tablename__ = "users"

    ROLE_CUSTOMER = "customer"
    ROLE_PROFESSIONAL = "professional"
    ROLE_ADMIN = "admin"
    ROLES = (ROLE_CUSTOMER, ROLE_PROFESSIONAL, ROLE_ADMIN)

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30))
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_CUSTOMER)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    # Only filled for professionals
    professional = db.relationship("Professional", back_populates="user", uselist=False)
    # Appointments this user booked as a customer
    appointments = db.relationship(
        "Appointment", back_populates="customer", order_by="Appointment.starts_at",
        foreign_keys="Appointment.customer_id",
    )
    notifications = db.relationship(
        "Notification", back_populates="user", order_by="Notification.id.desc()",
        cascade="all, delete-orphan",
    )

    def set_password(self, plain_password):
        self.password_hash = generate_password_hash(plain_password)

    def check_password(self, plain_password):
        return check_password_hash(self.password_hash, plain_password)

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_professional(self):
        return self.role == self.ROLE_PROFESSIONAL

    @property
    def is_customer(self):
        return self.role == self.ROLE_CUSTOMER

    WALK_IN_DOMAIN = "walk-in.thebestschedule.local"

    @property
    def has_real_email(self):
        """Walk-in customers created by the admin may not have an email."""
        return not self.email.endswith("@" + self.WALK_IN_DOMAIN)

    @property
    def unread_count(self):
        return sum(1 for n in self.notifications if n.read_at is None)

    @property
    def first_name(self):
        return self.name.split()[0]

    @staticmethod
    def normalize_email(email):
        return (email or "").strip().lower()

    @classmethod
    def find_by_email(cls, email):
        return db.session.execute(
            db.select(cls).where(cls.email == cls.normalize_email(email))
        ).scalar_one_or_none()

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
