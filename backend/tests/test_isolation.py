"""One user must never see or change another user's data."""

import pytest

from tests.conftest import DEMO_CSV, upload


@pytest.fixture
def owner_setup(user_client, workspace):
    ds = upload(user_client, workspace["id"], "demo.csv", DEMO_CSV.read_bytes()).json()
    run = user_client.post(f"/api/v1/business/datasets/{ds['id']}/analyses/overview").json()
    recs = user_client.get(f"/api/v1/business/workspaces/{workspace['id']}/recommendations").json()
    conv = user_client.post("/api/v1/assistant/messages", json={"message": "hello"}).json()["conversation"]
    opp = user_client.post(
        "/api/v1/career/opportunities",
        json={
            "title": "Data intern",
            "organization": "Example Co",
            "kind": "internship",
            "source_url": "https://example.com/jobs/1",
        },
    ).json()
    user_client.put("/api/v1/career/my-skills", json={"levels": {"excel": 2}})
    plan = user_client.post("/api/v1/career/plans", json={"role_key": "data_analyst"}).json()
    return {
        "ws": workspace["id"],
        "ds": ds["id"],
        "run": run["id"],
        "rec": recs[0]["id"],
        "conv": conv["id"],
        "opp": opp["id"],
        "plan": plan["id"],
        "item": plan["items"][0]["id"],
    }


@pytest.fixture
def intruder(make_client):
    c = make_client()
    c.register(email="intruder@example.com")
    return c


def test_reads_are_isolated(owner_setup, intruder):
    s = owner_setup
    for path in (
        f"/api/v1/business/workspaces/{s['ws']}",
        f"/api/v1/business/workspaces/{s['ws']}/datasets",
        f"/api/v1/business/datasets/{s['ds']}",
        f"/api/v1/business/datasets/{s['ds']}/preview",
        f"/api/v1/business/analyses/{s['run']}",
        f"/api/v1/business/workspaces/{s['ws']}/analyses",
        f"/api/v1/business/workspaces/{s['ws']}/recommendations",
        f"/api/v1/assistant/conversations/{s['conv']}",
        f"/api/v1/career/plans/{s['plan']}",
    ):
        response = intruder.get(path)
        assert response.status_code == 404, path
    assert intruder.get("/api/v1/business/workspaces").json() == []
    assert intruder.get("/api/v1/career/opportunities").json() == []
    assert intruder.get("/api/v1/assistant/conversations").json()["total"] == 0


def test_writes_are_isolated(owner_setup, intruder):
    s = owner_setup
    attempts = [
        ("POST", f"/api/v1/business/datasets/{s['ds']}/analyses/overview", None),
        ("POST", f"/api/v1/business/datasets/{s['ds']}/scenarios", {"price_change_pct": 5}),
        ("POST", f"/api/v1/business/datasets/{s['ds']}/analyses/customers", None),
        ("POST", f"/api/v1/business/datasets/{s['ds']}/analyses/associations", None),
        ("POST", f"/api/v1/business/datasets/{s['ds']}/analyses/reorder", {"budget": 1000}),
        ("PUT", f"/api/v1/business/datasets/{s['ds']}/mapping", {"mapping": {"date": "x"}}),
        ("DELETE", f"/api/v1/business/datasets/{s['ds']}", None),
        ("PATCH", f"/api/v1/business/recommendations/{s['rec']}", {"status": "accepted"}),
        ("DELETE", f"/api/v1/business/workspaces/{s['ws']}", None),
        ("PATCH", f"/api/v1/career/opportunities/{s['opp']}", {"status": "applied"}),
        ("DELETE", f"/api/v1/career/opportunities/{s['opp']}", None),
        ("PATCH", f"/api/v1/career/plan-items/{s['item']}", {"status": "done"}),
        ("DELETE", f"/api/v1/assistant/conversations/{s['conv']}", None),
    ]
    for method, path, body in attempts:
        response = intruder.request(method, path, json=body)
        assert response.status_code == 404, (method, path, response.status_code)
    response = upload(intruder, s["ws"], "x.csv", b"date,total\n2024-01-01,5\n")
    assert response.status_code == 404


def test_assistant_cannot_use_other_users_workspace(owner_setup, intruder):
    response = intruder.post(
        "/api/v1/assistant/messages", json={"message": "analyse my sales", "workspace_id": owner_setup["ws"]}
    )
    assert response.status_code == 404
    # Without an explicit workspace the assistant only sees the intruder's (none).
    reply = intruder.post("/api/v1/assistant/messages", json={"message": "analyse my sales"}).json()
    assert reply["response"]["status"] == "needs_input"
    assert reply["response"]["error_code"] == "workspace_required"


def test_continuing_someone_elses_conversation_is_rejected(owner_setup, intruder):
    response = intruder.post("/api/v1/assistant/messages", json={"message": "hello", "conversation_id": owner_setup["conv"]})
    assert response.status_code == 404


def test_viewer_cannot_modify_workspace(owner_setup, user_client, make_client, db):
    from app.models import BusinessMembership, User

    viewer = make_client()
    viewer.register(email="viewer@example.com")
    viewer_id = db.query(User).filter_by(email="viewer@example.com").one().id
    db.add(BusinessMembership(workspace_id=owner_setup["ws"], user_id=viewer_id, role="viewer"))
    db.commit()
    assert viewer.get(f"/api/v1/business/datasets/{owner_setup['ds']}").status_code == 200
    assert viewer.delete(f"/api/v1/business/datasets/{owner_setup['ds']}").status_code == 403
    assert viewer.patch(f"/api/v1/business/recommendations/{owner_setup['rec']}", json={"status": "accepted"}).status_code == 403
