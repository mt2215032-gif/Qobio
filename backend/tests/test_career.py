from datetime import date, timedelta

import pytest


def test_reference_data_is_seeded(user_client):
    roles = user_client.get("/api/v1/career/roles").json()
    assert {r["key"] for r in roles} == {
        "data_analyst",
        "frontend_developer",
        "backend_developer",
        "digital_marketer",
        "ui_ux_designer",
    }
    role = user_client.get("/api/v1/career/roles/data_analyst").json()
    assert all(r["rationale_ar"] and r["rationale_en"] for r in role["requirements"])
    assert all(res["url"].startswith("https://") for r in role["requirements"] for res in r["resources"])
    assert user_client.get("/api/v1/career/roles/astronaut").status_code == 404


def test_skill_levels_are_validated(user_client):
    assert user_client.put("/api/v1/career/my-skills", json={"levels": {"excel": 5}}).status_code == 422
    assert user_client.put("/api/v1/career/my-skills", json={"levels": {"not_a_skill": 1}}).status_code in (404, 422)
    user_client.put("/api/v1/career/my-skills", json={"levels": {"excel": 2, "sql": 1}})
    user_client.put("/api/v1/career/my-skills", json={"levels": {"excel": 2, "sql": 0}})  # full replace; 0 removes
    mine = {s["skill_key"]: s["level"] for s in user_client.get("/api/v1/career/my-skills").json()}
    assert mine == {"excel": 2}


def test_gap_formula_matches_hand_computation(user_client):
    user_client.put("/api/v1/career/my-skills", json={"levels": {"excel": 2, "sql": 3, "python": 1}})
    reqs = user_client.get("/api/v1/career/roles/data_analyst").json()["requirements"]
    mine = {"excel": 2, "sql": 3, "python": 1}
    have = sum(min(mine.get(r["skill_key"], 0), r["target_level"]) * r["importance"] for r in reqs)
    need = sum(r["target_level"] * r["importance"] for r in reqs)
    gap = user_client.get("/api/v1/career/gap?role=data_analyst").json()
    assert gap["readiness_pct"] == round(100 * have / need, 1)
    by_key = {s["skill_key"]: s for s in gap["skills"]}
    assert by_key["sql"]["status"] == "met" and by_key["excel"]["status"] == "partial"
    assert by_key["statistics"]["status"] == "missing"
    priorities = [s["priority"] for s in gap["skills"]]
    assert priorities == sorted(priorities, reverse=True)


def test_gap_without_role_asks_for_one(user_client):
    response = user_client.get("/api/v1/career/gap")
    assert response.status_code in (404, 409, 422)


def test_plan_lifecycle_and_progress(user_client):
    user_client.put("/api/v1/career/my-skills", json={"levels": {"html_css": 3}})
    plan = user_client.post("/api/v1/career/plans", json={"role_key": "frontend_developer"}).json()
    assert plan["status"] == "active" and plan["progress"] == {"done": 0, "total": len(plan["items"]), "pct": 0.0}
    assert "html_css" not in {i["skill_key"] for i in plan["items"]}  # already met
    stages = [i["stage"] for i in plan["items"]]
    assert stages == sorted(stages) and all(i["milestone_ar"] and i["milestone_en"] for i in plan["items"])

    # Only one active plan: creating another for a different role needs explicit replacement.
    conflict = user_client.post("/api/v1/career/plans", json={"role_key": "backend_developer"})
    assert conflict.status_code == 409
    item = plan["items"][0]
    updated = user_client.patch(f"/api/v1/career/plan-items/{item['id']}", json={"status": "done", "note": "finished"}).json()
    assert updated["progress"]["done"] == 1

    replaced = user_client.post("/api/v1/career/plans", json={"role_key": "backend_developer", "replace_active": True}).json()
    plans = user_client.get("/api/v1/career/plans").json()
    assert {p["id"]: p["status"] for p in plans}[plan["id"]] == "archived"
    assert user_client.get("/api/v1/career/plans/active").json()["id"] == replaced["id"]
    assert user_client.delete(f"/api/v1/career/plans/{replaced['id']}").status_code == 204


def test_opportunities_require_a_real_source(user_client):
    base = {"title": "Junior analyst", "organization": "Example Co", "kind": "job"}
    assert user_client.post("/api/v1/career/opportunities", json=base).status_code == 422
    assert user_client.post("/api/v1/career/opportunities", json={**base, "source_url": "javascript:alert(1)"}).status_code == 422
    soon = (date.today() + timedelta(days=5)).isoformat()
    past = (date.today() - timedelta(days=1)).isoformat()
    a = user_client.post(
        "/api/v1/career/opportunities", json={**base, "source_url": "https://example.com/a", "deadline": soon}
    ).json()
    user_client.post("/api/v1/career/opportunities", json={**base, "source_url": "https://example.com/b", "deadline": past})
    listed = user_client.get("/api/v1/career/opportunities").json()
    assert [o["is_expired"] for o in listed] == [True, False]
    assert listed[1]["days_to_deadline"] == 5
    progress = user_client.get("/api/v1/career/progress").json()
    assert [o["id"] for o in progress["opportunities"]["deadlines_within_14_days"]] == [a["id"]]
    assert progress["opportunities"]["expired_still_open"] == 1
    patched = user_client.patch(f"/api/v1/career/opportunities/{a['id']}", json={"status": "applied"})
    assert patched.json()["status"] == "applied"


@pytest.mark.parametrize("weekly_hours", [0, 100])
def test_profile_validation(user_client, weekly_hours):
    assert user_client.put("/api/v1/career/profile", json={"weekly_hours": weekly_hours}).status_code == 422


def test_profile_round_trip(user_client):
    body = {
        "education_level": "bachelor",
        "field_of_study": "Commerce",
        "target_role_key": "data_analyst",
        "interests": ["data", "  data ", ""],
        "weekly_hours": 10,
    }
    out = user_client.put("/api/v1/career/profile", json=body)
    assert out.status_code == 200, out.text
    assert out.json()["interests"] == ["data"]
    assert user_client.get("/api/v1/career/gap").json()["role"]["key"] == "data_analyst"
