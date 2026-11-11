import os


class Settings:
    """Default (development) settings."""

    SECRET_KEY = os.getenv("TBS_SECRET_KEY", "local-development-key")
    SQLALCHEMY_DATABASE_URI = os.getenv("TBS_DATABASE_URL", "sqlite:///the_best_schedule.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Administrator account created by `flask seed`
    ADMIN_EMAIL = os.getenv("TBS_ADMIN_EMAIL", "admin@thebestschedule.com")
    ADMIN_PASSWORD = os.getenv("TBS_ADMIN_PASSWORD", "admin123")


class TestSettings(Settings):
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
