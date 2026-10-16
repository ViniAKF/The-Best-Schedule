from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.contas import contas_bp
from app.models import Conta


def _pagina_seguinte():
    """Volta para a página pedida antes do login, aceitando só caminhos internos."""
    alvo = request.args.get("next", "")
    partes = urlsplit(alvo)
    if alvo.startswith("/") and not alvo.startswith("//") and not partes.scheme and not partes.netloc:
        return alvo
    return url_for("site.inicio")


@contas_bp.route("/login", methods=["GET", "POST"])
def entrar():
    if current_user.is_authenticated:
        return redirect(url_for("site.inicio"))

    if request.method == "GET":
        return render_template("contas/entrar.html")

    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")
    conta = Conta.buscar_por_email(email)

    if not conta or not conta.senha_confere(senha):
        flash("Não encontramos uma conta com esse e-mail e senha.", "erro")
        return render_template("contas/entrar.html", email=email), 401

    login_user(conta, remember=request.form.get("manter_conectado") == "on")
    flash(f"Bem-vindo(a), {conta.primeiro_nome}!", "sucesso")
    return redirect(_pagina_seguinte())


@contas_bp.post("/logout")
@login_required
def sair():
    logout_user()
    flash("Sessão encerrada. Até a próxima!", "info")
    return redirect(url_for("site.inicio"))
