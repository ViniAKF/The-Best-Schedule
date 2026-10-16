def test_pagina_inicial_abre(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert "The Best" in resposta.get_data(as_text=True)


def test_login_com_dados_corretos(client):
    resposta = client.post(
        "/login", data={"email": "Maria@Exemplo.com", "senha": "segredo123"}, follow_redirects=True
    )
    pagina = resposta.get_data(as_text=True)
    assert resposta.status_code == 200
    assert "Olá, Maria" in pagina


def test_login_com_senha_errada(client):
    resposta = client.post("/login", data={"email": "maria@exemplo.com", "senha": "errada"})
    assert resposta.status_code == 401


def test_login_ignora_redirecionamento_externo(client):
    resposta = client.post(
        "/login?next=https://site-malicioso.com",
        data={"email": "maria@exemplo.com", "senha": "segredo123"},
    )
    assert resposta.status_code == 302
    assert resposta.headers["Location"] == "/"


def test_logout(client):
    client.post("/login", data={"email": "maria@exemplo.com", "senha": "segredo123"})
    resposta = client.post("/logout", follow_redirects=True)
    assert "Sessão encerrada" in resposta.get_data(as_text=True)
