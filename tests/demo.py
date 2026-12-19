"""Record real Chromium frames with CDP, including the second session."""

import sys, subprocess, base64, time, tempfile, os
from playwright.sync_api import sync_playwright

url = "http://127.0.0.1:8128"


def run(p, tmp):
    b = p.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--enable-unsafe-swiftshader"],
    )
    a = b.new_page(viewport=dict(width=1080, height=660))
    a.request.post(url + "/api/login", data=dict(code="test"))
    a.request.post(
        url + "/api/edit",
        data=dict(
            action="access", role="player", id="20", code="example-only-demo", rev=0
        ),
    )
    viewer = b.new_page(viewport=dict(width=1080, height=660))
    viewer.request.post(url + "/api/login", data=dict(code="example-only-demo"))
    for page in [viewer, a]:
        page.goto(url)
        page.locator(".symbol").first.wait_for()
    a.bring_to_front()
    a.wait_for_timeout(1200)
    frames = []

    def record(page):
        c = page.context.new_cdp_session(page)

        def frame(e):
            f = tmp + "/frame" + str(len(frames)) + ".jpg"
            open(f, "wb").write(base64.b64decode(e["data"]))
            frames.append((f, e["metadata"]["timestamp"]))
            c.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})

        c.on("Page.screencastFrame", frame)
        c.send("Page.startScreencast", dict(format="jpeg", quality=84, everyNthFrame=1))
        return c

    def click(n):
        a.get_by_role("button", name=n, exact=True).first.click()
        a.wait_for_timeout(500)

    c = record(a)
    a.wait_for_timeout(800)
    click("Приблизить")
    a.mouse.move(344, 281)
    a.mouse.down()
    a.mouse.move(720, 440, steps=9)
    a.mouse.up()
    click("К Сероцку")
    click("Мастер")
    click("Редактор объектов")
    click("Маркер")
    a.mouse.click(612, 280)
    a.get_by_label("Название", exact=True).fill("Полевой пост")
    click("Сохранить")
    click("Закрыть")
    click("Игровое время")
    click("Закат")
    click("Закрыть")
    click("Погода")
    a.locator("select").first.select_option(label="Дождь")
    a.wait_for_timeout(1000)
    click("Закрыть")
    click("Мастер")
    click("Туман войны")
    click("Кисть")
    a.mouse.move(245, 150)
    a.mouse.down()
    a.mouse.move(400, 430, steps=7)
    a.mouse.up()
    a.wait_for_timeout(600)
    click("Завершить")
    click("Опубликовать")
    viewer.get_by_title("Полевой пост").wait_for()
    c.send("Page.stopScreencast")
    viewer.bring_to_front()
    c = record(viewer)
    viewer.wait_for_timeout(1300)
    viewer.get_by_title("Полевой пост").click()
    viewer.wait_for_timeout(1300)
    c.send("Page.stopScreencast")
    b.close()
    print(len(frames), "frames")
    with open(tmp + "/list", "w") as f:
        for (name, t), (_, t2) in zip(frames, frames[1:]):
            print(
                "file '" + name + "'\nduration " + str(max(0.04, min(0.6, t2 - t))),
                file=f,
            )
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            tmp + "/list",
            "-vf",
            "fps=20",
            "-threads",
            "2",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "docs/demo.mp4",
        ],
        check=True,
    )


with tempfile.TemporaryDirectory() as tmp:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server.app:app", "--port", "8128"],
        env={
            **os.environ,
            "DATABASE_URL": tmp + "/world.db",
            "MASTER_KEY": "test",
            "PUBLIC_URL": "",
        },
        stdout=subprocess.DEVNULL,
    )
    try:
        time.sleep(3)
        with sync_playwright() as p:
            run(p, tmp)
    finally:
        proc.terminate()
        proc.wait()
