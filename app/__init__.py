"""The Best Schedule: online booking back end for beauty and aesthetics salons."""
from flask import Flask

from app.config import Settings
from app.extensions import db, login_manager
from app.formatting import register_filters


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)

    db.init_app(app)
    login_manager.init_app(app)
    register_filters(app)

    from app.security import init_security

    init_security(app)

    from app import integrations, scheduling

    app.jinja_env.globals.update(
        can_cancel=scheduling.can_cancel,
        can_complete=scheduling.can_complete,
        can_mark_no_show=scheduling.can_mark_no_show,
        whatsapp_link=integrations.whatsapp_link,
        booking_message=integrations.booking_message,
    )

    from app.admin import admin_bp
    from app.api import api_bp
    from app.auth import auth_bp
    from app.booking import booking_bp
    from app.dashboard import dashboard_bp
    from app.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(api_bp)

    from app import errors

    errors.register(app)

    from app.commands import seed, send_reminders

    app.cli.add_command(seed)
    app.cli.add_command(send_reminders)

    with app.app_context():
        db.create_all()

    return app
