"""The Best Schedule: back-end de agendamento online para salão de beleza e estética."""
import click
from flask import Flask, current_app

from app.config import Settings
from app.extensions import db, login_manager


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)

    db.init_app(app)
    login_manager.init_app(app)

    from app.contas import contas_bp
    from app.site import site_bp

    app.register_blueprint(site_bp)
    app.register_blueprint(contas_bp)

    app.cli.add_command(create_tables)
    app.cli.add_command(seed_admin)

    with app.app_context():
        db.create_all()

    return app


@click.command("create-tables")
def create_tables():
    """Cria as tabelas do banco de dados."""
    db.create_all()
    click.echo("Tabelas criadas.")


@click.command("seed-admin")
def seed_admin():
    """Cria a conta de administrador (credenciais definidas em config.py / variáveis TBS_ADMIN_*)."""
    from app.models import Conta

    email = current_app.config["ADMIN_EMAIL"]
    if Conta.buscar_por_email(email):
        click.echo(f"A conta {email} já existe.")
        return

    admin = Conta(nome="Administração", email=email, papel=Conta.PAPEL_ADMIN)
    admin.definir_senha(current_app.config["ADMIN_PASSWORD"])
    db.session.add(admin)
    db.session.commit()
    click.echo(f"Administrador criado: {email}")
