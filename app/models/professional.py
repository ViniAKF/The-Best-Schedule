from app.extensions import db


class Professional(db.Model):
    """Work profile of a salon employee (hairdresser, barber, manicurist, ...).

    A professional signs up on their own, but only appears to customers
    after the administration approves the account.
    """

    __tablename__ = "professionals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"), nullable=False)
    job_title = db.Column(db.String(80), nullable=False)
    bio = db.Column(db.String(500), nullable=False, default="")
    approved = db.Column(db.Boolean, nullable=False, default=False)
    active = db.Column(db.Boolean, nullable=False, default=True)

    user = db.relationship("User", back_populates="professional")
    area = db.relationship("Area", back_populates="professionals")
    appointments = db.relationship(
        "Appointment", back_populates="professional", order_by="Appointment.starts_at"
    )

    @property
    def name(self):
        return self.user.name

    @property
    def is_bookable(self):
        """Customers can only choose professionals that are approved and active."""
        return self.approved and self.active

    @classmethod
    def bookable(cls):
        return (
            db.session.execute(
                db.select(cls).where(cls.approved.is_(True), cls.active.is_(True))
            )
            .scalars()
            .all()
        )

    @classmethod
    def pending(cls):
        return (
            db.session.execute(db.select(cls).where(cls.approved.is_(False))).scalars().all()
        )

    def __repr__(self):
        return f"<Professional {self.user_id} {self.job_title}>"
