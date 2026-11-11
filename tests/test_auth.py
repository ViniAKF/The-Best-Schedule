def test_home_page_lists_areas_and_team(client):
    page = client.get("/").get_data(as_text=True)
    assert "Barber" in page
    assert "Pedro Alves" in page


def test_login_with_valid_credentials(client, login):
    response = login("Maria@Example.com")
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard/"


def test_login_with_wrong_password(login):
    assert login("maria@example.com", "wrong-password").status_code == 401


def test_login_ignores_external_redirect(client):
    response = client.post(
        "/login?next=https://malicious.example",
        data={"email": "maria@example.com", "password": "secret123"},
    )
    assert response.headers["Location"] == "/dashboard/"


def test_logout(client, login):
    login("maria@example.com")
    response = client.post("/logout", follow_redirects=True)
    assert "logged out" in response.get_data(as_text=True)
