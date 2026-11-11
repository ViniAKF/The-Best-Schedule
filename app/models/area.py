from app.extensions import db


class Area(db.Model):
    """A section of the salon, such as Hair or Nails."""

    __tablename__ = "areas"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")

    professionals = db.relationship("Professional", back_populates="area")
    services = db.relationship("Service", back_populates="area", order_by="Service.name")

    @classmethod
    def all_sorted(cls):
        return db.session.execute(db.select(cls).order_by(cls.name)).scalars().all()

    def __repr__(self):
        return f"<Area {self.name}>"
