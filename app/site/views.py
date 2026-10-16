from flask import render_template

from app.site import site_bp

# Conteúdo provisório da vitrine. Na Sprint 2 passa a vir dos modelos de áreas e serviços.
AREAS_DO_SALAO = [
    {"nome": "Cabelo", "descricao": "Corte, escova, coloração e tratamentos capilares."},
    {"nome": "Estética facial", "descricao": "Limpeza de pele, hidratação e design de sobrancelhas."},
    {"nome": "Manicure e pedicure", "descricao": "Cuidados com as unhas, esmaltação e spa dos pés."},
    {"nome": "Massagens", "descricao": "Relaxante, modeladora e drenagem linfática."},
]

PASSOS = [
    "Escolha a área e o serviço que deseja.",
    "Veja os profissionais e os horários livres.",
    "Confirme o agendamento e receba a confirmação.",
]


@site_bp.get("/")
def inicio():
    return render_template("site/inicio.html", areas=AREAS_DO_SALAO, passos=PASSOS)
