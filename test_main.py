from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_crud_flow():
    # 1. Create
    res = client.post("/tasks/", json={"title": "VS Code Task", "description": "Testing debug flow"})
    assert res.status_code == 201
    task_id = res.json()["id"]

    # 2. Read
    res = client.get(f"/tasks/{task_id}")
    assert res.status_code == 200
    assert res.json()["title"] == "VS Code Task"

    # 3. Update
    res = client.patch(f"/tasks/{task_id}", json={"completed": True})
    assert res.status_code == 200
    assert res.json()["completed"] is True

    # 4. Delete
    res = client.delete(f"/tasks/{task_id}")
    assert res.status_code == 204
