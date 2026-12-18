"""API tests. Each test gets its own temporary database (tmp_path), so the
real tickets.db is never touched."""
import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app, db_path


@pytest.fixture
def client(tmp_path):
    """TestClient wired to a fresh SQLite file inside pytest's tmp_path."""
    test_db = str(tmp_path / "test_tickets.db")
    db.init_db(test_db)
    app.dependency_overrides[db_path] = lambda: test_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_ticket(client, **overrides):
    """Helper: create a ticket through the API and return the response JSON."""
    body = {"title": "Fix login bug", "description": "500 on submit", "priority": "high"}
    body.update(overrides)
    response = client.post("/tickets", json=body)
    assert response.status_code == 201
    return response.json()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_list_tickets(client):
    created = make_ticket(client)
    assert created["status"] == "open"          # new tickets start open
    assert created["priority"] == "high"

    listed = client.get("/tickets").json()
    assert [t["id"] for t in listed] == [created["id"]]


def test_update_ticket_status_and_priority(client):
    ticket = make_ticket(client)

    response = client.patch(f"/tickets/{ticket['id']}", json={"status": "in_progress"})
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    assert response.json()["priority"] == "high"   # untouched field is preserved

    response = client.patch(
        f"/tickets/{ticket['id']}", json={"status": "done", "priority": "low"}
    )
    assert response.json()["status"] == "done"
    assert response.json()["priority"] == "low"

    # The change was really saved, not just echoed back.
    assert client.get("/tickets").json()[0]["status"] == "done"


def test_update_missing_ticket_returns_404(client):
    response = client.patch("/tickets/9999", json={"status": "done"})
    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"title": ""},                               # empty title
        {"title": "   "},                            # whitespace-only title
        {"title": "ok", "priority": "urgent"},       # invalid priority
        {"description": "no title at all"},          # missing title
    ],
)
def test_create_validation_errors_return_422(client, payload):
    assert client.post("/tickets", json=payload).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "finished"},    # invalid status
        {"priority": "urgent"},    # invalid priority
        {},                        # nothing to update
    ],
)
def test_update_validation_errors_return_422(client, payload):
    ticket = make_ticket(client)
    assert client.patch(f"/tickets/{ticket['id']}", json=payload).status_code == 422


def test_filter_tickets_by_status_and_priority(client):
    a = make_ticket(client, title="A", priority="low")
    make_ticket(client, title="B", priority="high")
    client.patch(f"/tickets/{a['id']}", json={"status": "done"})

    assert [t["title"] for t in client.get("/tickets?status=done").json()] == ["A"]
    assert [t["title"] for t in client.get("/tickets?priority=high").json()] == ["B"]
    assert client.get("/tickets?status=bogus").status_code == 422


def test_delete_ticket(client):
    ticket = make_ticket(client)
    assert client.delete(f"/tickets/{ticket['id']}").status_code == 204
    assert client.get("/tickets").json() == []
    assert client.delete(f"/tickets/{ticket['id']}").status_code == 404


def test_data_persists_in_sqlite_file(tmp_path):
    """Data written through the db layer survives reconnecting (i.e. a restart)."""
    path = str(tmp_path / "persist.db")
    db.init_db(path)
    created = db.create_ticket(path, "Persist me")
    assert db.get_ticket(path, created["id"])["title"] == "Persist me"
