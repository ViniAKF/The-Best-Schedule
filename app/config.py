import os


class Settings:
    """Configurações padrão (desenvolvimento)."""

    SECRET_KEY = os.getenv("TBS_SECRET_KEY", "chave-local-de-desenvolvimento")
    SQLALCHEMY_DATABASE_URI = os.getenv("TBS_DATABASE_URL", "sqlite:///the_best_schedule.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Credenciais do administrador criado pelo comando `flask seed-admin`
    ADMIN_EMAIL = os.getenv("TBS_ADMIN_EMAIL", "admin@thebestschedule.com")
    ADMIN_PASSWORD = os.getenv("TBS_ADMIN_PASSWORD", "admin123")


class TestSettings(Settings):
    TESTING = True
    SECRET_KEY = "teste"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
