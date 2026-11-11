"""The Best Schedule: online booking back end for beauty and aesthetics salons."""
from flask import Flask

from app.config import Settings
from app.extensions import db, login_manager


def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)

    db.init_app(app)
    login_manager.init_app(app)

    from app.admin import admin_bp
    from app.auth import auth_bp
    from app.dashboard import dashboard_bp
    from app.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)

    from app.commands import seed

    app.cli.add_command(seed)

    with app.app_context():
        db.create_all()

    return app
