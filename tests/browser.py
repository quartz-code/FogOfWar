from playwright.sync_api import sync_playwright
import subprocess, time, tempfile, os, sys, base64, json
from pathlib import Path

out = Path(os.getenv("SHOTS", "../qa"))
url = "http://127.0.0.1:8127"
errors = []


def run(p):
    b = p.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--enable-unsafe-swiftshader"],
    )
    a = b.new_page(viewport=dict(width=1360, height=840))
    a.set_default_timeout(30000)

    def api(path, d=None, page=a):
        r = (
            page.request.post(url + "/api/" + path, data=d)
            if d is not None
            else page.request.get(url + "/api/" + path)
        )
        assert r.ok, r.text()
        return r.json()

    api("login", dict(code="test"))
    api(
        "edit",
        dict(action="access", id="200", role="player", rev=0, code="example-only-test"),
    )
    player = b.new_page(
        viewport=dict(width=390, height=844), is_mobile=True, has_touch=True
    )
    api("login", dict(code="example-only-test"), player)
    for page in [a, player]:
        page.on(
            "console",
            lambda x: errors.append(x.text[:260]) if x.type == "error" else None,
        )
        page.on("pageerror", lambda x: errors.append(str(x)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(url)
        page.locator(".symbol").first.wait_for()

    def click(name):
        a.get_by_role("button", name=name, exact=True).first.click()

    def shot(n, page=a):
        page.wait_for_timeout(650)
        print(n, errors, flush=True)
        page.screenshot(path=out / (n + ".png"))

    if os.getenv("TOUR"):
        from tour import tour

        return tour(a, player, click, api, errors)
    shot("14_desktop_interface")
    shot("13_mobile_interface", player)
    click("Отдалить")
    shot("07_map_overview")
    click("К Сероцку")
    a.wait_for_timeout(500)
    click("Южные хутора")
    shot("17_object_details")
    click("Закрыть")
    click("Мастер")
    shot("15_admin_panel")
    click("Редактор объектов")
    shot("16_map_editor")
    click("Маркер")
    a.mouse.click(768, 403)
    a.get_by_label("Название", exact=True).fill("Полевой пост")
    click("Сохранить")
    a.get_by_text("Опубликовать", exact=True).wait_for()
    click("Закрыть")
    click("Опубликовать")
    player.get_by_title("Полевой пост").wait_for()
    print("sync OK", flush=True)
    click("Игровое время")
    shot("time")
    click("Закрыть")
    shot("08_map_day")
    for k, n in [
        ("Закат", "09_map_sunset"),
        ("+3 ч", "10_map_night"),
        ("Рассвет", None),
        ("+6 ч", None),
    ]:
        click("Игровое время")
        click(k)
        a.wait_for_timeout(450)
        click("Закрыть")
        if n:
            shot(n)
    for k, n in [("Густой туман", "11_map_fog"), ("Дождь", "12_map_rain")]:
        click("Погода")
        a.get_by_label("Условия").select_option(label=k)
        a.wait_for_timeout(700)
        if k == "Дождь":
            shot("18_weather_controls")
        click("Закрыть")
        shot(n)
    click("Мастер")
    click("Туман войны")
    click("Кисть")
    a.mouse.move(680, 330)
    a.mouse.down()
    a.mouse.move(820, 680, steps=10)
    a.mouse.up()
    a.wait_for_timeout(500)
    click("Завершить")
    shot("war")
    click("Опубликовать")
    player.locator(".fog").wait_for()
    player.set_viewport_size(dict(width=844, height=390))
    shot("landscape", player)
    click("Метка")
    a.mouse.click(566, 373)
    a.get_by_label("Название", exact=True).fill("Тест")
    click("Сохранить")
    click("Тест")
    click("Редактировать")
    click("Удалить")
    a.get_by_title("Тест").wait_for(state="detached")
    print(
        "fps",
        a.evaluate(
            """async()=>await new Promise(resolve=>{let t=performance.now(),n=0;function frame(){n++;if(performance.now()-t>2000)resolve(n*1000/(performance.now()-t));else requestAnimationFrame(frame)}frame()})"""
        ),
        flush=True,
    )
    print(errors)
    assert not errors
    b.close()


with tempfile.TemporaryDirectory() as tmp:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server.app:app", "--port", "8127"],
        env={
            **os.environ,
            "DATABASE_URL": tmp + "/world.db",
            "MASTER_KEY": "test",
            "PUBLIC_URL": "",
        },
        stdout=subprocess.DEVNULL,
    )
    try:
        import socket

        for _ in range(120):
            try:
                socket.create_connection(("127.0.0.1", 8127), 1).close()
                break
            except OSError:
                time.sleep(0.25)
        with sync_playwright() as p:
            run(p)
    finally:
        proc.terminate()
        proc.wait()
