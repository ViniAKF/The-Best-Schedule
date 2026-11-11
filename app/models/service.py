from app.extensions import db
from app.formatting import money

# Which professional performs which service (many-to-many)
professional_services = db.Table(
    "professional_services",
    db.Column("professional_id", db.Integer, db.ForeignKey("professionals.id"), primary_key=True),
    db.Column("service_id", db.Integer, db.ForeignKey("services.id"), primary_key=True),
)


class Service(db.Model):
    """Something the salon sells: a haircut, a manicure, a massage..."""

    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"), nullable=False)
    name = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")
    duration_min = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(8, 2), nullable=False)
    # Extra words the search should understand (synonyms, Portuguese terms...)
    keywords = db.Column(db.String(255), nullable=False, default="")
    active = db.Column(db.Boolean, nullable=False, default=True)

    area = db.relationship("Area", back_populates="services")
    professionals = db.relationship(
        "Professional", secondary=professional_services, back_populates="services"
    )

    @property
    def price_label(self):
        return money(self.price)

    @property
    def duration_label(self):
        hours, minutes = divmod(self.duration_min, 60)
        if hours and minutes:
            return f"{hours}h {minutes}min"
        return f"{hours}h" if hours else f"{minutes} min"

    @property
    def bookable_professionals(self):
        return sorted((p for p in self.professionals if p.is_bookable), key=lambda p: p.name)

    @classmethod
    def active_sorted(cls):
        return (
            db.session.execute(
                db.select(cls).where(cls.active.is_(True)).order_by(cls.area_id, cls.name)
            )
            .scalars()
            .all()
        )

    def __repr__(self):
        return f"<Service {self.name}>"
