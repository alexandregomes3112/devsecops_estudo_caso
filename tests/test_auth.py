import pytest
from app import create_app, db


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path/'test.db'}")
    monkeypatch.setenv("SECRET_KEY", "test")
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as c:
        yield c


def register(client, u="alice", p="secret123"):
    return client.post("/register", data={"username": u, "password": p},
                       follow_redirects=True)


def login(client, u="alice", p="secret123"):
    return client.post("/login", data={"username": u, "password": p},
                       follow_redirects=True)


def test_register_and_login(client):
    register(client)
    rv = login(client)
    assert b"Tarefas" in rv.data


def test_login_failure(client):
    register(client)
    rv = login(client, p="wrongpass")
    assert b"Credenciais" in rv.data


def test_protected_route_requires_auth(client):
    rv = client.get("/tasks", follow_redirects=True)
    assert b"Login" in rv.data
