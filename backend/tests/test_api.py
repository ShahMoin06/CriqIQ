import pytest

from app import create_app


@pytest.fixture()
def client():
    return create_app().test_client()


@pytest.mark.parametrize("path", ["/", "/chase", "/team", "/venue", "/api/health"])
def test_pages_render(client, path):
    assert client.get(path).status_code == 200


def test_legacy_routes_redirect(client):
    assert client.get("/dashboard").status_code == 301
    assert client.get("/strategy").status_code == 301


def test_chase_endpoint(client):
    r = client.post("/api/chase", json={"target": 180, "current": 126, "balls": 36, "wickets": 6})
    data = r.get_json()
    assert r.status_code == 200
    assert data["state"]["runs_needed"] == 54
    assert 0 < data["analysis"]["win_probability"] < 100
    assert data["plan"]["found"]
    assert set(data["intent_model"]) == {"Aggressive", "Balanced", "Defensive"}


@pytest.mark.parametrize("body", [{"target": "x", "current": 1, "balls": 6, "wickets": 3},
                                  {"target": 100, "current": 1, "balls": 500, "wickets": 3},
                                  {"target": 100, "current": 1, "balls": 6}, []])
def test_chase_rejects_bad_input(client, body):
    r = client.post("/api/chase", json=body)
    assert r.status_code == 400 and "error" in r.get_json()


def test_what_if(client):
    data = client.post("/api/what-if", json={"runs_needed": 40, "balls": 30, "wickets": 5}).get_json()
    by_key = {s["key"]: s for s in data["scenarios"]}
    assert by_key["wicket"]["delta"] < 0 < by_key["boundary"]["delta"]


def test_simulate_is_reproducible_with_seed(client):
    body = {"runs_needed": 30, "balls": 24, "wickets": 5, "intent": "Aggressive", "seed": 7}
    a, b = (client.post("/api/simulate", json=body).get_json() for _ in range(2))
    assert a == b and a["balls_left"] == 23


def test_simulate_rejects_finished_chase(client):
    r = client.post("/api/simulate", json={"runs_needed": 0, "balls": 5, "wickets": 3, "intent": "Balanced"})
    assert r.status_code == 400


def test_team_endpoint(client):
    ok = client.post("/api/team", json={"budget": 100, "max_overseas": 4})
    assert ok.status_code == 200 and len(ok.get_json()["team"]) == 11
    bad = client.post("/api/team", json={"budget": 72, "locked": ["Owen Fletcher", "Faizan Malik", "Haris Wasim"]})
    assert bad.status_code == 422 and bad.get_json()["reason"]
    assert client.post("/api/team", json={"budget": "lots"}).status_code == 400


def test_venues_without_dataset(client):
    data = client.get("/api/venues").get_json()
    assert data["available"] in (True, False)
