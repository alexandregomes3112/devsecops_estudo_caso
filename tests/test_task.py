import pytest
from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path/'test.db'}")
    monkeypatch.setenv("SECRET_KEY", "test")
    app = create_app()
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as c:
        c.post("/register", data={"username": "bob", "password": "secret123"})
        c.post("/login", data={"username": "bob", "password": "secret123"})
        yield c


def test_create_and_list_task(client):
    client.post("/tasks/create", data={"title": "Comprar pão"},
                follow_redirects=True)
    rv = client.get("/tasks")
    assert b"Comprar p" in rv.data


def test_search_task(client):
    client.post("/tasks/create", data={"title": "Estudar DevSecOps"})
    rv = client.get("/tasks?q=DevSec")
    assert b"DevSecOps" in rv.data


def test_health(client):
    rv = client.get("/health")
    assert rv.status_code == 200
