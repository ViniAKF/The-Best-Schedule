from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


class Conta(UserMixin, db.Model):
    """Pessoa que acessa o sistema: cliente do salão ou administração."""

    __tablename__ = "contas"

    PAPEL_CLIENTE = "cliente"
    PAPEL_ADMIN = "admin"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    senha_hash = db.Column(db.String(256), nullable=False)
    papel = db.Column(db.String(20), nullable=False, default=PAPEL_CLIENTE)
    criada_em = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    def definir_senha(self, senha_em_texto):
        self.senha_hash = generate_password_hash(senha_em_texto)

    def senha_confere(self, senha_em_texto):
        return check_password_hash(self.senha_hash, senha_em_texto)

    @property
    def eh_admin(self):
        return self.papel == self.PAPEL_ADMIN

    @property
    def primeiro_nome(self):
        return self.nome.split()[0]

    @classmethod
    def buscar_por_email(cls, email):
        email = (email or "").strip().lower()
        return db.session.execute(db.select(cls).where(cls.email == email)).scalar_one_or_none()

    def __repr__(self):
        return f"<Conta {self.email} ({self.papel})>"


@login_manager.user_loader
def carregar_conta(conta_id):
    return db.session.get(Conta, int(conta_id))
