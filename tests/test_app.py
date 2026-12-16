"""The saved model and the web API."""

import pytest
from fastapi.testclient import TestClient

from app.main import app, recommender

client = TestClient(app)
MATRIX = recommender.search("the matrix", 1)[0]


def test_pages_load():
    assert "NextReel" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/api/health").json()["status"] == "ok"


def test_every_profile_gets_its_rows():
    profiles = client.get("/api/profiles").json()
    assert len(profiles) == 4
    for profile in profiles:
        rows = client.post("/api/home", json={"ratings": profile["ratings"]}).json()["rows"]
        assert len(rows[0]["movies"]) == 10
        rated = {int(movie) for movie in profile["ratings"]}
        for row in rows:
            assert row["movies"]
            assert rated.isdisjoint(movie["id"] for movie in row["movies"])


def test_different_tastes_get_different_picks():
    space, romance = client.get("/api/profiles").json()[:2]
    picks = [
        {m["id"] for m in client.post("/api/home", json=p).json()["rows"][0]["movies"]}
        for p in ({"ratings": space["ratings"]}, {"ratings": romance["ratings"]})
    ]
    assert len(picks[0] & picks[1]) <= 3


def test_details_explain_the_pick():
    sequel = recommender.search("matrix: reloaded", 1)[0]
    reply = client.post(f"/api/movies/{sequel}", json={"ratings": {MATRIX: 5}}).json()
    assert reply["reasons"][0]["title"] == "The Matrix"
    assert 1 <= reply["movie"]["predicted"] <= 5
    assert sum(reply["star_counts"]) == reply["movie"]["n_ratings"]


def test_search():
    titles = [movie["title"] for movie in client.get("/api/search?q=godfather").json()]
    assert "The Godfather" in titles
    assert client.get("/api/search?q=zzzzzz").json() == []


@pytest.mark.parametrize(
    ("ratings", "status"), [({}, 422), ({"999999": 5}, 404), ({"-1": 5}, 404), ({"1": 9}, 422)]
)
def test_bad_requests_get_clear_errors(ratings, status):
    assert client.post("/api/home", json={"ratings": ratings}).status_code == status


def test_map_and_results():
    reply = client.post("/api/map", json={"ratings": {MATRIX: 5}}).json()
    assert len(reply["points"]) == len(reply["titles"]) == len(recommender.titles)
    assert len(reply["picks"]) == 10
    assert "Dynamic hybrid (v2)" in client.get("/api/results").json()["ranking"]
