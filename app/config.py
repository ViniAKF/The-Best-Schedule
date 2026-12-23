import os


class Settings:
    """Default (development) settings."""

    SECRET_KEY = os.getenv("TBS_SECRET_KEY", "local-development-key")
    SQLALCHEMY_DATABASE_URI = os.getenv("TBS_DATABASE_URL", "sqlite:///the_best_schedule.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Administrator account created by `flask seed`
    ADMIN_EMAIL = os.getenv("TBS_ADMIN_EMAIL", "admin@thebestschedule.com")
    ADMIN_PASSWORD = os.getenv("TBS_ADMIN_PASSWORD", "admin123")

    # Booking rules
    SLOT_MINUTES = 30  # start times are offered every 30 minutes
    BOOKING_DAYS_AHEAD = 30  # how far ahead customers can book
    MIN_NOTICE_MINUTES = 60  # no bookings starting in less than 1 hour
    CANCEL_NOTICE_HOURS = 2  # customers can cancel up to 2 hours before

    # Email (optional). Without MAIL_SERVER, messages only go to the in-app inbox.
    MAIL_SERVER = os.getenv("TBS_MAIL_SERVER", "")
    MAIL_PORT = int(os.getenv("TBS_MAIL_PORT", "587"))
    MAIL_USE_TLS = os.getenv("TBS_MAIL_USE_TLS", "1") == "1"
    MAIL_USERNAME = os.getenv("TBS_MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("TBS_MAIL_PASSWORD", "")
    MAIL_SENDER = os.getenv("TBS_MAIL_SENDER", "The Best Schedule <no-reply@thebestschedule.com>")


class TestSettings(Settings):
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    MAIL_SERVER = ""
