from datetime import timedelta


def money(value):
    """Brazilian real format: R$ 1.234,50"""
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def register_filters(app):
    app.jinja_env.filters["money"] = money
    app.jinja_env.filters["minutes"] = lambda value: timedelta(minutes=value)
