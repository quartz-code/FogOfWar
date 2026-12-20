import os, time, asyncio
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import (
    Message,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
    MenuButtonWebApp,
)
from server.data import db, migrate

dp = Dispatcher()


def describe(cmd, w):
    c = w["clock"]
    a = w["weather"]
    dt = datetime.fromisoformat(c["date"]) + timedelta(
        seconds=max(0, time.time() - c["anchor"]) * c["rate"]
    )
    return {
        "time": dt.strftime("%d.%m.%Y · %H:%M"),
        "weather": f"{a['kind']} · {a['temp']:+g} °C · ветер {a['wind']:g} м/с",
        "help": "/map — карта · /time — время · /weather — погода · /admin — мастер",
        "start": "Добро пожаловать в кампанию «" + w["title"] + "».",
    }.get(cmd, w["title"])


@dp.message(Command("start", "map", "time", "weather", "help", "admin"))
async def handle(m: Message):
    cmd = m.text.split("@")[0].split()[0][1:]
    with db() as (_, d):
        role = d["users"].get(str(m.from_user.id))
        if not role or cmd == "admin" and role != "master":
            if m.chat.type == "private":
                await m.answer("Обратитесь к мастеру. Ваш ID " + str(m.from_user.id))
            return
        text = describe(cmd, d["live"])
    private = m.chat.type == "private"
    args = (
        dict(
            web_app=WebAppInfo(
                url=os.environ["PUBLIC_URL"] + ("/?admin" if cmd == "admin" else "/")
            )
        )
        if private
        else dict(url="https://t.me/" + os.environ["BOT_NAME"] + "?startapp=" + cmd)
    )
    btn = InlineKeyboardButton(text="Открыть карту", **args)
    await m.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[btn]]))


async def announcements(bot):
    target = os.getenv("NOTIFY_CHAT_ID")
    if not target:
        return
    last = time.time()
    while True:
        await asyncio.sleep(10)
        with db() as (_, d):
            if not d["live"]["notify"] or d.get("announcement", 0) <= last:
                continue
            last = d["announcement"]
            text = (
                d["live"]["title"]
                + " · обновлена карта · "
                + describe("time", d["live"])
            )
        try:
            await bot.send_message(target, text)
        except Exception:
            print("Не удалось отправить объявление")


async def main():
    migrate()
    bot = Bot(os.environ["BOT_TOKEN"])
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="Карта", web_app=WebAppInfo(url=os.environ["PUBLIC_URL"])
        )
    )
    task = asyncio.create_task(announcements(bot))
    try:
        await dp.start_polling(bot)
    finally:
        task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
