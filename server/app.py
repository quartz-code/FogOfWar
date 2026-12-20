from .data import *
import io, base64
from fastapi import FastAPI, WebSocket, Request, Response, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from aiogram.utils.web_app import safe_parse_webapp_init_data
from PIL import Image
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    migrate()
    yield


app = FastAPI(lifespan=lifespan)
origin = os.getenv("PUBLIC_URL", "").rstrip("/")
clients = {}


def check(ok, status=403, msg="Нет доступа"):
    if not ok:
        raise HTTPException(status, msg)


@app.middleware("http")
async def guard(req: Request, next):
    if req.method == "POST" and origin and req.headers.get("origin") != origin:
        return Response(status_code=403)
    if int(req.headers.get("content-length", "0")) > 12000000:
        return Response(status_code=413)
    try:
        r = await next(req)
    except ValueError:
        return Response(status_code=422)
    r.headers["Cache-Control"] = (
        "public,max-age=86400"
        if req.url.path.startswith(("/tiles/", "/height/", "/landscape/"))
        else "no-store"
    )
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


def user(req, c, d, admin=False):
    row = sql(
        c,
        "SELECT uid FROM sessions WHERE token=? AND expires>?",
        key(req.cookies.get("fog", "")),
        int(time.time()),
    ).fetchone()
    check(row and row[0] in d["users"], 401)
    if admin:
        check(d["users"][row[0]] == "master")
    return row[0]


def session(c, d, u, r):
    check(u in d["users"])
    sql(c, "DELETE FROM sessions WHERE expires<?", int(time.time()))
    token = secrets.token_urlsafe(36)
    sql(
        c, "INSERT INTO sessions VALUES(?,?,?)", key(token), u, int(time.time()) + 86400
    )
    r.set_cookie(
        "fog",
        token,
        httponly=True,
        secure=origin.startswith("https:"),
        samesite="lax",
        max_age=86400,
    )
    return True


@app.post("/api/login")
def login(b: dict, r: Response):
    with db() as (c, d):
        u = d["codes"].get(key(str(b.get("code", ""))))
        if b.get("init") and os.getenv("BOT_TOKEN"):
            try:
                t = safe_parse_webapp_init_data(os.environ["BOT_TOKEN"], b["init"])
                check(abs(time.time() - t.auth_date.timestamp()) < 600)
                u = str(t.user.id)
            except Exception:
                raise HTTPException(403, "Недействительная сессия Telegram")
        return session(c, d, u, r)


def marks(d, u, admin):
    return [
        m
        for m in d["marks"]
        if m["owner"] == u
        or m["visibility"] == "public"
        or (admin and m["visibility"] == "master")
    ]


@app.get("/api/signed")
def signed(req: Request):
    try:
        with db() as (c, d):
            return bool(user(req, c, d))
    except HTTPException:
        return False


@app.get("/api/state")
def state(req: Request, edit: bool = False, preview: str = ""):
    with db() as (c, d):
        u = user(req, c, d, edit or bool(preview))
        master = d["users"][u] == "master"
        w = (d["draft"] or d["live"]) if edit else d["live"]
        sides = d.get("sides", {})
        side = (
            preview[1:]
            if preview in ("@Soviet", "@German")
            else sides.get(preview or u, "Unknown")
        )
        filtered = w if master and not preview else project(w, preview or u, side)
        if preview == "@clean":
            filtered = {**filtered, "objects": [], "strokes": [], "fog": False}
        result = dict(
            me=u,
            master=master,
            world=filtered,
            side=side,
            marks=[
                m
                for m in marks(d, preview or u, master and not preview)
                if preview != "@clean" and (not preview or m["visibility"] == "public")
            ],
            rev=d["rev"],
            now=time.time(),
            pending=bool(d["draft"]) if master else False,
        )
        if master and not preview:
            result.update(
                users=d["users"],
                sides=sides,
                assets=[a[0] for a in c.execute("SELECT id FROM images")],
                history=c.execute(
                    "SELECT id,uid,stamp,action FROM audit ORDER BY stamp DESC LIMIT 50"
                ).fetchall(),
            )
        return result


async def broadcast(event):
    for ws in list(clients):
        try:
            with db() as (c, d):
                user(ws, c, d)
            await ws.send_json(event)
        except HTTPException:
            clients.pop(ws, None)
            await ws.close(code=1008)
        except Exception:
            clients.pop(ws, None)


@app.websocket("/api/ws")
async def socket(ws: WebSocket):
    if origin and ws.headers.get("origin") != origin:
        return await ws.close()
    with db() as (c, d):
        user(ws, c, d)
    await ws.accept()
    clients[ws] = 1
    try:
        while True:
            await ws.receive_text()
    except Exception:
        pass
    finally:
        clients.pop(ws, None)


@app.post("/api/edit")
async def edit(req: Request, b: dict):
    action = b.get("action")
    with db(True) as (c, d):
        u = user(req, c, d, True)
        check(b.get("rev") == d["rev"], 409, "Версия изменилась. Обновите страницу.")
        snap = d["draft"] or d["live"]
        if action in ("save", "publish"):
            w = World.model_validate(b["world"]).model_dump(mode="json")
            if action == "save":
                d["draft"] = w
            else:
                snap = d["live"]
                d.update(live=w, draft=None)
        elif action == "discard":
            d["draft"] = None
        elif action == "restore":
            row = sql(c, "SELECT snapshot FROM audit WHERE id=?", b["id"]).fetchone()
            check(row)
            d["draft"] = json.loads(row[0])
        elif action == "demo":
            w = World.model_validate(snap).model_dump(mode="json")
            w["objects"] += [
                o
                for o in demonstration()
                if not any(o["id"] == m["id"] for m in w["objects"])
            ]
            d["draft"] = w
        elif action == "access":
            uid = str(b["id"]).strip()
            check(uid and uid != u and b["role"] in ["master", "player", "remove"])
            side = b.get("side", "Unknown")
            check(
                side in ["Soviet", "German", "Civilian", "Neutral", "Unknown"]
                and not uid.startswith("@")
            )
            d.setdefault("sides", {})[uid] = side
            d["codes"] = {k: v for k, v in d["codes"].items() if v != uid}
            sql(c, "DELETE FROM sessions WHERE uid=?", uid)
            if b["role"] == "remove":
                d["users"].pop(uid, None)
            else:
                d["users"][uid] = b["role"]
                if b.get("code"):
                    check(len(b["code"]) >= 16, 422, "Ключ от 16 символов")
                    d["codes"][key(b["code"])] = uid
        else:
            raise HTTPException(400)
        sql(
            c,
            "INSERT INTO audit VALUES(?,?,?,?,?)",
            secrets.token_hex(8),
            u,
            int(time.time() * 1000),
            action,
            json.dumps(snap),
        )
        d["rev"] += 1
        if action == "publish" and d["live"]["notify"] and b.get("announce"):
            d["announcement"] = time.time()
    if action in ("publish", "access"):
        await broadcast({"refresh": True})
    return d["rev"]


@app.post("/api/mark")
async def mark(req: Request, b: dict):
    with db(True) as (c, d):
        u = user(req, c, d)
        master = d["users"][u] == "master"
        old = next((m for m in d["marks"] if m["id"] == b["id"]), None)
        check(not old or old["owner"] == u or master and old["visibility"] != "private")
        if old:
            d["marks"].remove(old)
        if not b.get("delete"):
            check(master or d["live"]["allowMarks"] or old)
            m = Item.model_validate(
                {**b, "layer": "Отметки", "kind": "point", "images": [], "notes": ""}
            )
            check(m.visibility in ["public", "private", "master"] and m.icon.isalpha())
            d["marks"].append(
                dict(**m.model_dump(mode="json"), owner=old["owner"] if old else u)
            )
    await broadcast({"refresh": True})
    return True


@app.post("/api/ping")
async def ping(req: Request, p: Point):
    with db() as (c, d):
        user(req, c, d)
    await broadcast({"ping": p})
    return True


@app.post("/api/upload")
def upload(req: Request, file: UploadFile):
    with db() as (c, d):
        user(req, c, d, True)
        try:
            im = Image.open(file.file, formats=["JPEG", "PNG", "WEBP"])
        except (OSError, Image.DecompressionBombError):
            raise HTTPException(422, "Недопустимый формат")
        check(im.width * im.height < 16000000, 413)
        im.thumbnail((1800, 1800))
        buf = io.BytesIO()
        im.convert("RGBA").save(buf, format="WEBP", quality=90)
        path = "/api/image/" + secrets.token_hex(16)
        sql(
            c,
            "INSERT INTO images VALUES(?,?)",
            path,
            base64.b64encode(buf.getvalue()).decode(),
        )
        return path


@app.get("/api/image/{id}")
def image(req: Request, id: str):
    with db() as (c, d):
        u = user(req, c, d)
        path = "/api/image/" + id
        check(
            d["users"][u] == "master"
            or any(
                path in o["images"] or path == o["icon"]
                for o in project(d["live"], u, d.get("sides", {}).get(u, "Unknown"))[
                    "objects"
                ]
            )
        )
        if id in ("presenceA", "presenceB"):
            from pathlib import Path

            return Response(
                (Path(__file__).parent / "overlays" / (id[-1] + ".webp")).read_bytes(),
                media_type="image/webp",
                headers={"Cache-Control": "private, no-store"},
            )
        row = sql(c, "SELECT body FROM images WHERE id=?", path).fetchone()
        check(row, 404)
        return Response(
            base64.b64decode(row[0]),
            media_type="image/webp",
            headers={"Cache-Control": "private, no-store"},
        )


if os.path.isdir("dist"):
    app.mount("/", StaticFiles(directory="dist", html=True))
