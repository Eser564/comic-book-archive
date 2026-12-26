import pytest
from fastapi.testclient import TestClient

import storage
from main import app

SERIES = {"title": "Berserk", "publisher": "Planet Manga", "genre": "Dark fantasy"}


@pytest.fixture
def client(tmp_path, monkeypatch):
	monkeypatch.setattr(storage, "DATA_FILE", tmp_path / "archive.json")
	with TestClient(app) as test_client:
		yield test_client


@pytest.fixture
def series_id(client):
	response = client.post("/api/series", json=SERIES)
	assert response.status_code == 201
	return response.json()["id"]


def comic(sid, **changes):
	return {"series_id": sid, "volume_number": 1, "author": "Kentaro Miura", "status": "unread", **changes}


def wish(sid, **changes):
	return {"series_id": sid, "volume_number": 2, "target_price": 5.5, **changes}


def test_pages(client):
	assert client.get("/", follow_redirects=False).status_code == 307
	assert client.get("/comics").status_code == 200


def test_series_crud(client, series_id):
	url = f"/api/series/{series_id}"
	assert client.get(url).json()["title"] == "Berserk"
	updated = client.patch(url, json={"genre": "Seinen"}).json()
	assert (updated["genre"], updated["title"]) == ("Seinen", "Berserk")
	assert len(client.get("/api/series").json()) == 1
	assert client.delete(url).status_code == 204
	assert client.get(url).status_code == 404


@pytest.mark.parametrize("path, make, change", [
	("/api/comics", comic, {"status": "reading"}),
	("/api/wishlist", wish, {"target_price": 8.5}),
])
def test_item_crud(client, series_id, path, make, change):
	created = client.post(path, json=make(series_id))
	assert created.status_code == 201
	url = f"{path}/{created.json()['id']}"
	assert client.get(url).status_code == 200
	updated = client.patch(url, json=change)
	assert updated.status_code == 200
	assert change.items() <= updated.json().items()
	assert len(client.get(path).json()) == 1
	assert client.delete(url).status_code == 204
	assert client.get(url).status_code == 404


def test_duplicates_and_linked_series(client, series_id):
	assert client.post("/api/comics", json=comic(series_id)).status_code == 201
	assert client.post("/api/comics", json=comic(series_id)).status_code == 409
	assert client.post("/api/wishlist", json=wish(series_id, volume_number=1)).status_code == 409
	assert client.delete(f"/api/series/{series_id}").status_code == 409


@pytest.mark.parametrize("path, make, changes", [
	("/api/comics", comic, {"series_id": 999}),
	("/api/comics", comic, {"rating": 0}),
	("/api/comics", comic, {"rating": 11}),
	("/api/comics", comic, {"status": "finished"}),
	("/api/comics", comic, {"extra": "field"}),
	("/api/wishlist", wish, {"target_price": 0}),
])
def test_invalid_data(client, series_id, path, make, changes):
	assert client.post(path, json=make(series_id, **changes)).status_code == 422
	assert client.get(path).json() == []


@pytest.mark.parametrize("path", ["/api/series/999", "/api/comics/999", "/api/wishlist/999"])
def test_unknown_id(client, path):
	assert client.get(path).status_code == 404
	assert client.delete(path).status_code == 404


def test_corrupted_file_stops_startup(tmp_path, monkeypatch):
	broken = tmp_path / "archive.json"
	broken.write_text("{broken", encoding="utf-8")
	monkeypatch.setattr(storage, "DATA_FILE", broken)
	with pytest.raises(RuntimeError), TestClient(app):
		pass
