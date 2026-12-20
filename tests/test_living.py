from fastapi.testclient import TestClient
from server import data
from server.app import app
import json
from pathlib import Path
from PIL import Image
import math


def test_perspectives(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "DB", str(tmp_path / "world.db"))
    monkeypatch.setattr(data, "PG", False)
    monkeypatch.setenv("MASTER_KEY", "private")
    with TestClient(app) as gm:
        assert gm.post("/api/login", json={"code": "private"}).is_success
        for rev, (side, allow, deny, secret) in enumerate(
            [("Soviet", "A", "B", "21.02725048"), ("German", "B", "A", "21.03813269")]
        ):
            code = "private-player-code-" + side
            assert gm.post(
                "/api/edit",
                json=dict(
                    action="access",
                    role="player",
                    id=str(701 + rev),
                    side=side,
                    code=code,
                    rev=rev,
                ),
            ).is_success
            with TestClient(app) as player:
                assert player.post("/api/login", json={"code": code}).is_success
                res = player.get("/api/state")
                assert "presence" + allow in res.text
                assert not any(
                    v in res.text
                    for v in [
                        "presence" + deny,
                        "place" + deny,
                        secret,
                        "knowledge",
                        "notes",
                    ]
                )
                assert player.get("/api/state?preview=@German").status_code == 403
                assert player.get("/api/image/presence" + deny).status_code == 403
                assert player.get("/api/image/presence" + allow).status_code == 200
                assert (
                    gm.get("/api/state?edit=true&preview=@" + side).json()["world"]
                    == res.json()["world"]
                )
        assert not gm.get("/api/state?preview=@clean").json()["world"]["objects"]
        w = gm.get("/api/state").json()["world"]
        obj = next(i for i in w["objects"] if i["id"] == "artB")
        obj["knowledge"]["Soviet"] = "suspected"
        view = json.dumps(data.project(w, "701", "Soviet"))
        assert (
            "suspected" in view
            and "presenceB" not in view
            and "21.02725048" not in view
        )
        w.update(fog=True, fogMode="stale", shade=True)
        assert "suspected" not in json.dumps(data.project(w, "701", "Soviet"))


def test_xyz():
    for k, s in json.loads(Path("src/areas.json").read_text()).items():
        for z in range(14, 19):
            for lon, lat in [s["detail"], s["center"], *s["bounds"]]:
                x = int((lon + 180) / 360 * 2**z)
                y = int(
                    (1 - math.asinh(math.tan(math.radians(lat))) / math.pi)
                    * 2 ** (z - 1)
                )
                with Image.open(f"public/landscape/{k}/{z}/{x}/{y}.webp") as im:
                    assert im.size == (512, 512)
                    im.load()
