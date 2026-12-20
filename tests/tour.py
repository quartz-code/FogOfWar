"""Run via TOUR=1 python tests/browser.py. All actions use the production UI."""

import json, base64, time
from pathlib import Path


def tour(a, player, click, api, errors):
    out = Path("../views")
    out.mkdir(exist_ok=True)
    a.set_viewport_size(dict(width=1920, height=1080))
    a.set_default_timeout(45000)

    def take(name, page=a, delay=1600):
        page.wait_for_timeout(delay)
        print(name, errors[:4], flush=True)
        page.screenshot(path=out / (name + ".png"))

    take("18_map_day")
    take("26_mobile_interface", player)
    player.close()

    def sample(name, act=lambda: None):
        a.evaluate(
            """()=>{window.tr=[];let end=performance.now()+2400;function frame(t){tr.push(t);if(t<end)requestAnimationFrame(frame)}requestAnimationFrame(frame)}"""
        )
        act()
        a.wait_for_timeout(2550)
        print(
            name,
            a.evaluate("()=>[tr.length,(tr.length-1)*1000/(tr.at(-1)-tr[0])]"),
            flush=True,
        )

    sample("idle")
    sample("pan", lambda: pan(a))
    sample("zoom", lambda: click("К дворам"))
    take("C_max")
    assert a.evaluate(
        "performance.getEntriesByType('resource').some(r=>r.name.includes('/C/19/'))"
    )
    click("К Сероцку")
    a.wait_for_timeout(1400)
    click("Линейка")
    for xy in [(534, 512), (939, 386), (1083, 594)]:
        a.mouse.click(*xy)
    a.locator(".tools b").wait_for()
    take("route")
    click("Завершить")
    click("Поиск")
    a.get_by_placeholder("Название или категория").fill("Каролино")
    a.locator("aside").get_by_text("Каролино", exact=False).first.wait_for()
    click("Закрыть")
    click("Мастер")
    take("27_admin_panel")
    sample("editor")
    click("Редактор объектов")
    take("editor")
    click("Закрыть")
    take("25_master_perspective")
    if __import__("os").getenv("CHECK_C"):
        return
    import os

    frames = out.parent / "capture"
    frames.mkdir(exist_ok=True)
    stream = a.context.new_cdp_session(a)
    label_capture = [""]
    counts = {}

    def frame(e):
        stream.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        tag = label_capture[0]
        if tag and counts.get(tag, 0) < 52:
            counts[tag] = counts.get(tag, 0) + 1
            (frames / f"{tag}-{counts[tag]:03}.jpg").write_bytes(
                base64.b64decode(e["data"])
            )

    stream.on("Page.screencastFrame", frame)

    def record(tag):
        label_capture[0] = tag
        if tag:
            stream.send(
                "Page.startScreencast", dict(format="jpeg", quality=87, everyNthFrame=1)
            )
        else:
            stream.send("Page.stopScreencast")

    for k, n, label in [
        ("A", "23_soviet_perspective", "Советская"),
        ("B", "24_german_perspective", "Немецкая"),
    ]:
        a.get_by_label("Участок").select_option(k)
        take(k + "_map", delay=2900)
        click("Мастер")
        click(label)
        a.get_by_role("button", name=label + " · Назад").wait_for()
        click("К дворам")
        take(n, delay=3600)
        click(label + " · Назад")
        a.wait_for_timeout(950)
    a.get_by_label("Участок").select_option("C")
    a.wait_for_timeout(2400)
    record("clock")
    click("Игровое время")
    take("clock")
    click("Закат")
    a.wait_for_timeout(1300)
    click("Закрыть")
    take("sunset")
    record("")
    click("Игровое время")
    click("+3 ч")
    a.wait_for_timeout(950)
    click("Закрыть")
    take("19_map_night")
    for t in ["Рассвет", "+6 ч"]:
        click("Игровое время")
        click(t)
        a.wait_for_timeout(1000)
        click("Закрыть")
    for k, n in [
        ("Дождь", "20_map_rain"),
        ("Густой туман", "21_map_fog"),
        ("Ясно", "clear"),
    ]:
        if k == "Дождь":
            record("rain")
        click("Погода")
        a.get_by_label("Условия").select_option(label=k)
        a.wait_for_timeout(1100)
        if k == "Дождь":
            take("rain_settings")
        click("Закрыть")
        take(n, delay=2400)
        if k == "Дождь":
            record("")
            sample("rain")
    click("Мастер")
    record("war")
    click("Туман войны")
    click("Кисть")
    a.mouse.move(1320, 185)
    a.mouse.down()
    for x, y in [
        (1190, 370),
        (1210, 680),
        (1380, 760),
        (1630, 670),
        (1500, 470),
        (1490, 290),
        (1650, 180),
    ]:
        a.mouse.move(x, y, steps=4)
    a.mouse.up()
    a.wait_for_timeout(1450)
    click("Завершить")
    take("22_fog_of_war")
    record("")
    print(counts)
    sample("layers")
    print(errors[:10])
    assert not errors


def pan(a):
    a.mouse.move(1110, 345)
    a.mouse.down()
    a.mouse.move(986, 482, steps=8)
    a.mouse.up()
