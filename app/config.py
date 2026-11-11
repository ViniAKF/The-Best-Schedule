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


class TestSettings(Settings):
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
