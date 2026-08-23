import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app

# In-memory SQLite database dedicated for tests
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_frontend_ui(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "TaskFlow Manager" in response.text



def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "FastAPI is running" in data["message"]



def test_create_task_success(client):
    payload = {"title": "Learn FastAPI", "description": "Build high performance APIs", "completed": False}
    response = client.post("/tasks/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == "Learn FastAPI"
    assert data["description"] == "Build high performance APIs"
    assert data["completed"] is False
    assert "created_at" in data


def test_create_task_validation_error(client):
    # Missing required title
    response = client.post("/tasks/", json={"description": "No title provided"})
    assert response.status_code == 422

    # Empty title string (fails min_length=1)
    response = client.post("/tasks/", json={"title": ""})
    assert response.status_code == 422


def test_read_tasks_empty(client):
    response = client.get("/tasks/")
    assert response.status_code == 200
    assert response.json() == []


def test_read_tasks_pagination(client):
    for i in range(5):
        client.post("/tasks/", json={"title": f"Task {i+1}"})

    # Read with skip=2, limit=2
    response = client.get("/tasks/?skip=2&limit=2")
    assert response.status_code == 200
    tasks = response.json()
    assert len(tasks) == 2
    assert tasks[0]["title"] == "Task 3"
    assert tasks[1]["title"] == "Task 4"


def test_read_tasks_invalid_params(client):
    # Negative skip
    response = client.get("/tasks/?skip=-1")
    assert response.status_code == 422

    # Limit > 100
    response = client.get("/tasks/?limit=200")
    assert response.status_code == 422


def test_read_task_by_id_success(client):
    res = client.post("/tasks/", json={"title": "Specific Task", "description": "Details"})
    task_id = res.json()["id"]

    response = client.get(f"/tasks/{task_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Specific Task"


def test_read_task_by_id_not_found(client):
    response = client.get("/tasks/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_read_task_invalid_id(client):
    response = client.get("/tasks/0")
    assert response.status_code == 422


def test_update_task_partial(client):
    res = client.post("/tasks/", json={"title": "Original Title", "description": "Original Desc"})
    task_id = res.json()["id"]

    # Update only completion status
    patch_res = client.patch(f"/tasks/{task_id}", json={"completed": True})
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["completed"] is True
    assert updated["title"] == "Original Title"
    assert updated["description"] == "Original Desc"

    # Update only title
    patch_res2 = client.patch(f"/tasks/{task_id}", json={"title": "Updated Title"})
    assert patch_res2.status_code == 200
    assert patch_res2.json()["title"] == "Updated Title"


def test_update_task_not_found(client):
    response = client.patch("/tasks/999", json={"title": "Non-existent"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_delete_task_success(client):
    res = client.post("/tasks/", json={"title": "Task to delete"})
    task_id = res.json()["id"]

    # Delete
    del_res = client.delete(f"/tasks/{task_id}")
    assert del_res.status_code == 204

    # Verify it is deleted
    get_res = client.get(f"/tasks/{task_id}")
    assert get_res.status_code == 404


def test_delete_task_not_found(client):
    response = client.delete("/tasks/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"

