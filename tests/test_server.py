from fastapi.testclient import TestClient
from server import data
from server.app import app
from bot.__main__ import describe
from io import BytesIO
from PIL import Image
import time, os, json, hmac, hashlib
from urllib.parse import urlencode


def test_full(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DB", str(tmp_path / "campaign.db"))
    monkeypatch.setattr(data, "PG", False)
    monkeypatch.setenv("MASTER_KEY", "test-only")
    monkeypatch.setenv("MASTER_ID", "10")
    monkeypatch.setenv("BOT_TOKEN", "123:dummy")
    with TestClient(app) as a, TestClient(app) as p:
        assert a.get("/api/state").status_code == 401
        assert a.post("/api/login", json={"code": "test-only"}).is_success
        assert a.post(
            "/api/edit", json=dict(rev=0, action="access", role="player", id="250")
        ).is_success
        raw = dict(
            auth_date=str(int(time.time())),
            user=json.dumps(dict(id=250, first_name="Test")),
        )
        raw["hash"] = hmac.new(
            hmac.new(b"WebAppData", b"123:dummy", "sha256").digest(),
            "\n".join(f"{k}={v}" for k, v in sorted(raw.items())).encode(),
            "sha256",
        ).hexdigest()
        assert (
            p.post("/api/login", json={"init": urlencode(raw) + "x"}).status_code == 403
        )
        assert p.post("/api/login", json={"init": urlencode(raw)}).is_success
        assert p.get("/api/state?edit=true").status_code == 403
        assert p.post("/api/edit", json={}).status_code == 403
        buf = BytesIO()
        Image.new("RGB", (16, 16)).save(buf, "PNG")
        path = a.post("/api/upload", files={"file": buf.getvalue()}).json()
        w = a.get("/api/state").json()["world"]
        assert describe("time", w) == "19.10.1944 · 10:30"
        w["objects"][0].update(visibility="hidden", images=[path], name="SECRET")
        w["objects"][1].update(notes="SECRET")
        w["objects"][2].update(visibility="approx", description="SECRET")
        w.update(fog=True)
        w["clock"]["date"] = "1944-10-20T14:00:00"
        w["weather"]["kind"] = "Дождь"
        assert a.post("/api/edit", json=dict(rev=1, action="save", world=w)).is_success
        assert not p.get("/api/state").json()["world"]["fog"]
        with p.websocket_connect("/api/ws") as ws:
            assert a.post(
                "/api/edit", json=dict(rev=2, action="publish", world=w)
            ).is_success
            assert ws.receive_json()["refresh"]
        r = p.get("/api/state")
        assert "SECRET" not in r.text and r.json()["world"]["fog"]
        assert p.get(path).status_code == 403
        assert a.get(path).status_code == 200
        mark = dict(
            id="mine", name="Private", points=[[21.07, 52.498]], visibility="private"
        )
        assert p.post("/api/mark", json=mark).is_success
        assert "Private" not in a.get("/api/state").text
        assert p.post("/api/mark", json={"id": "mine", "delete": True}).is_success
        assert not p.get("/api/state").json()["marks"]
        tok = p.cookies["fog"]
    with TestClient(app) as p:
        p.cookies.set("fog", tok)
        assert p.get("/api/state").json()["world"]["weather"]["kind"] == "Дождь"
