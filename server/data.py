import os, json, time, sqlite3, secrets, hashlib
from contextlib import contextmanager
from typing import Literal, Annotated
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
import math

DB = os.getenv("DATABASE_URL", "fog.db")
PG = DB.startswith("postgres")


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_max_length=5000)


class Weather(Model):
    kind: str = "Переменная облачность"
    temp: float = 8
    cloud: float = 35
    humidity: float = 82
    rain: float = 0
    mist: float = 4
    wind: float = 3
    direction: float = 235
    sight: float = 9000
    transition: float = Field(default=2, ge=0, le=120)


class Clock(Model):
    date: datetime = datetime(1944, 10, 19, 10, 30)
    offset: float = Field(default=1, ge=-12, le=14)
    anchor: float = 0
    rate: float = Field(default=0, ge=0, le=600)


Point = tuple[
    Annotated[float, Field(ge=20, le=22)], Annotated[float, Field(ge=52, le=53)]
]


Side = Literal["Soviet", "German", "Neutral", "Civilian", "Unknown"]
Intel = Literal["unknown", "suspected", "confirmed", "outdated"]


class Item(Model):
    side: Side = "Civilian"
    knowledge: dict[Side, Intel] = {}
    intel: Intel = "confirmed"
    intelAt: str = ""
    source: str = ""
    variants: dict[str, str] = {}
    condition: str = ""

    id: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=100)
    category: str = "Ориентир"
    icon: str = "pin"
    points: list[Point] = Field(min_length=1, max_length=1500)
    kind: Literal["point", "polygon", "line", "circle", "image"] = "point"
    layer: str = "Объекты"
    color: str = Field(default="#593c27", pattern="^#[0-9a-fA-F]{6}$")
    opacity: float = Field(default=1, ge=0, le=1)
    visibility: Literal["public", "hidden", "approx", "private", "master"] = "public"
    audience: list[str] = []
    angle: float = 0
    radius: float = Field(default=30, gt=0, le=50000)
    description: str = ""
    summary: str = ""
    alt: str = ""
    status: str = ""
    notes: str = ""
    images: list[str] = []
    fields: dict[str, str] = {}


class Stroke(Model):
    points: list[Point] = Field(min_length=1, max_length=1500)
    closed: bool = False
    radius: float = Field(gt=0, le=50000)
    hide: bool
    audience: list[str] = []


class Zone(Model):
    point: Point
    radius: float = Field(gt=0)
    weather: Weather


class World(Model):
    fogMode: Literal["unexplored", "stale"] = "unexplored"

    title: str = "Туман Войны"
    clock: Clock = Clock()
    weather: Weather = Weather()
    zones: list[Zone] = []
    presets: dict[str, Weather] = {}
    fog: bool = False
    shade: bool = False
    strokes: list[Stroke] = []
    allowMarks: bool = True
    notify: bool = False
    layers: list[str] = ["Объекты", "Поселения", "Последствия боёв", "Сюжет"]
    objects: list[Item] = [
        Item(
            id=str(i),
            name=n,
            points=[p],
            icon=ic,
            category=c,
            description=d,
            layer="Поселения" if i == 0 else "Объекты",
        )
        for i, (n, p, ic, c, d) in enumerate(
            [
                (
                    "Южные хутора",
                    [21.066, 52.498],
                    "house",
                    "Хутор",
                    "Группа усадеб на высоком правом берегу Нарева, южнее Сероцка. Расположение дворов реконструировано для игры.",
                ),
                (
                    "Нарев",
                    [21.07445, 52.4987],
                    "river",
                    "Река",
                    "Участок исторической поймы. Береговая линия до строительства плотины показана приблизительно.",
                ),
                (
                    "Развилка",
                    [21.0653, 52.49755],
                    "flag",
                    "Дорога",
                    "Полевой проезд ведёт на восток к реке.",
                ),
                (
                    "Прибрежная роща",
                    [21.0704, 52.4958],
                    "forest",
                    "Лес",
                    "Смешанный лес на склоне над поймой.",
                ),
                (
                    "Дальний двор",
                    [21.069, 52.501],
                    "store",
                    "Хозяйство",
                    "Северная окраина хутора.",
                ),
            ]
        )
    ]


def key(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


def demonstration():
    objects = [
        Item(
            id="villageA",
            name="Побылково-Мале",
            category="Деревня",
            points=[(21.0374, 52.5556)],
            icon="house",
            layer="Поселения",
            alt="Pobyłkowo Małe",
        ),
        Item(
            id="villageB",
            name="Каролино",
            category="Деревня",
            points=[(21.0267, 52.5095)],
            icon="house",
            layer="Поселения",
            alt="Karolino",
        ),
    ]
    for code, side, p, n in [
        ("A", "Soviet", (21.03813269, 52.554437), "Санитарная стоянка"),
        ("B", "German", (21.02725048, 52.508509), "Обоз у дороги"),
    ]:
        knowledge = {
            k: "unknown" for k in ["Soviet", "German", "Civilian", "Neutral", "Unknown"]
        }
        knowledge[side] = "confirmed"
        common = dict(
            points=[p],
            side=side,
            knowledge=knowledge,
            category="Военный объект",
            source="Художественная реконструкция",
            intelAt="1944-10-19T10:30",
            description="Условная сцена, принадлежность конкретному подразделению не задана.",
        )
        objects.extend(
            [
                Item(
                    id="art" + code,
                    kind="image",
                    name=n + " · вид",
                    radius=21,
                    images=["/api/image/presence" + code],
                    **common,
                ),
                Item(
                    id="place" + code,
                    name=n,
                    icon="med" if code == "A" else "store",
                    **common,
                ),
            ]
        )
    return [i.model_dump(mode="json") for i in objects]


def initial():
    m = os.getenv("MASTER_ID", "admin")
    users = {m: "master"}
    codes = {}
    if os.getenv("MASTER_KEY"):
        codes[key(os.environ["MASTER_KEY"])] = m
    world = World().model_dump(mode="json")
    world["objects"] += demonstration()
    return dict(
        sides={},
        users=users,
        codes=codes,
        live=world,
        draft=None,
        marks=[],
        rev=0,
    )


def connect():
    if PG:
        import psycopg

        return psycopg.connect(DB)
    return sqlite3.connect(DB, timeout=10)


def sql(c, q, *args):
    return c.execute(q.replace("?", "%s") if PG else q, args)


def migrate():
    from pathlib import Path

    c = connect()
    with c:
        for q in Path(__file__).with_name("001.sql").read_text().split(";"):
            if q.strip():
                c.execute(q)
        sql(
            c,
            "INSERT INTO campaign VALUES(1,?) ON CONFLICT DO NOTHING",
            json.dumps(initial()),
        )
    c.close()


@contextmanager
def db(write=False):
    c = connect()
    try:
        with c:
            if write and not PG:
                c.execute("BEGIN IMMEDIATE")
            d = json.loads(
                c.execute(
                    "SELECT body FROM campaign WHERE id=1"
                    + (" FOR UPDATE" if write and PG else "")
                ).fetchone()[0]
            )
            yield c, d
            if write:
                sql(
                    c,
                    "UPDATE campaign SET body=? WHERE id=1",
                    json.dumps(d, ensure_ascii=False),
                )
    finally:
        c.close()


def covered(w, u, p):
    hidden = w["shade"]
    for stroke in w["strokes"]:
        if stroke["audience"] and u not in stroke["audience"]:
            continue
        coords = [
            ((x - p[0]) * 67900, (y - p[1]) * 111250) for x, y in stroke["points"]
        ]
        hit = False
        for (x, y), (a, b) in zip(
            coords, coords[1:] + ([coords[0]] if stroke["closed"] else [coords[-1]])
        ):
            if stroke["closed"]:
                if (y > 0) != (b > 0) and x - y * (a - x) / (b - y) > 0:
                    hit = not hit
            else:
                dx, dy = a - x, b - y
                t = max(0, min(1, -(x * dx + y * dy) / (dx * dx + dy * dy or 1)))
                if math.hypot(x + t * dx, y + t * dy) <= stroke["radius"]:
                    hit = True
        if hit:
            hidden = stroke["hide"]
    return hidden


def project(w, u, side="Unknown"):

    a = {
        **w,
        "objects": [],
        "presets": {},
        "notify": False,
        "strokes": [
            {**s, "audience": []}
            for s in w["strokes"]
            if not s["audience"] or u in s["audience"]
        ],
    }
    for i, o in enumerate(w["objects"]):
        if (
            o["visibility"] in ["hidden", "master", "private"]
            or o["audience"]
            and u not in o["audience"]
        ):
            continue
        status = o.get("knowledge", {}).get(
            side,
            "unknown"
            if o.get("side") in ("German", "Soviet")
            else o.get("intel", "confirmed"),
        )
        if status == "unknown":
            continue
        if (
            w["fog"]
            and w.get("fogMode") == "stale"
            and status != "confirmed"
            and covered(w, u, o["points"][0])
        ):
            continue
        o = {**o, "intel": status}
        if o.get("condition") in o.get("variants", {}):
            o["images"] = [o["variants"][o["condition"]]]
        if o["visibility"] == "approx" or status in ("suspected", "outdated"):
            x, y = o["points"][0]
            o = Item(
                id="area-" + key(str(i) + str(o["id"]))[:16],
                intel=status,
                side="Unknown",
                name="Устаревшие сведения"
                if status == "outdated"
                else "Неизвестный объект",
                points=[[round(x, 3), round(y, 3)]],
                kind="circle",
                radius=75,
                icon="unknown",
            ).model_dump(mode="json")
        a["objects"].append(
            {
                k: v
                for k, v in o.items()
                if k not in ("notes", "audience", "knowledge", "variants")
            }
        )
    return a
