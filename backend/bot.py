import asyncio
import io
import logging
import string
from datetime import datetime, timedelta, timezone

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from aiogram.types import InlineKeyboardButton as Button

from . import locale, service, storage
from .config import cfg, digest
from .images import LIMIT

dp = Dispatcher()
dp.message.filter(F.chat.type == "private")
dp.callback_query.filter(F.message.chat.type == "private")
commands = {
    "start": ("Начать", "Boshlash"),
    "app": ("Открыть приложение", "Ilovani ochish"),
    "help": ("Помощь", "Yordam"),
    "language": ("Изменить язык", "Tilni tanlash"),
    "history": ("История", "Tarix"),
    "privacy": ("Конфиденциальность", "Maxfiylik"),
}


def context(event):
    uid = digest("tg:" + str(event.from_user.id))
    p = storage.prefs(uid)
    lang_index = int(p["lang"] == "uz")
    return uid, p, lang_index, lambda ru, uz: (ru, uz)[lang_index]


def keyboard(*rows):
    return InlineKeyboardMarkup(inline_keyboard=[r for r in rows if r])


def cb(title, data):
    return Button(text=title, callback_data=data)


def mini_app():
    return WebAppInfo(url=cfg.app_url.rstrip("/") + "/")


def app_row(lang_index):
    if not cfg.app_url.startswith("https://"):
        return []
    return [Button(text=commands["app"][lang_index], web_app=mini_app())]


async def privacy(message, p, lang_index, t):
    text = t(
        "Локальная проверка идёт на сервере ISHONCH. Исходные сообщения и фото не сохраняем. В чате они остаются у Telegram. История хранит дату, тип, категорию и индекс. Отключение не удаляет старые записи, используйте /history.",
        "Mahalliy tekshiruv ISHONCH serverida bajariladi. Matn va rasmni saqlamaymiz. Chat Telegramda qoladi. Tarixda sana, tur, toifa va indeks saqlanadi. Eski yozuvlar /history orqali o‘chiriladi.",
    )
    rows = [
        [
            cb(
                t("Отключить историю", "Tarixni o‘chirish")
                if p["history"]
                else t("Включить историю", "Tarixni yoqish"),
                "history:" + str(int(not p["history"])),
            )
        ]
    ]
    if cfg.openai_api_key or cfg.google_api_key:
        text += t(
            "\nПо согласию OpenAI получает автоматически замаскированный текст, а Google Safe Browsing — префиксы хешей доменов. Маскировка может пропустить личные данные. Согласие действует до отключения.",
            "\nRozilik bilan OpenAI niqoblangan matnni, Google Safe Browsing domen xesh prefikslarini oladi. Ayrim shaxsiy ma’lumotlar qolishi mumkin. Rozilik o‘chirilguncha amal qiladi.",
        )
        rows.append(
            [
                cb(
                    t("Отключить облако", "Bulutni o‘chirish")
                    if p["cloud"]
                    else t("Разрешить облачный анализ", "Bulutli tahlilga roziman"),
                    "cloud:" + str(int(not p["cloud"])),
                )
            ]
        )
    else:
        text += t("\nОблачные API не подключены.", "\nBulutli API ulanmagan.")
    await message.answer(text, reply_markup=keyboard(*rows))


async def history(message, uid, lang_index, t, page=0):
    entries = storage.history(uid)
    page = max(0, min(page, (len(entries) - 1) // 6))
    lines = [commands["history"][lang_index] + f" · {len(entries)}"]
    rows = []
    for i, r in enumerate(entries[page * 6 : page * 6 + 6], 1):
        stamp = datetime.fromtimestamp(r["time"], timezone(timedelta(hours=5))).strftime("%d.%m.%y %H:%M")
        lines.append(f"{i}. {stamp} UZT · {r['score']}/100 · {r['category'][lang_index]}")
        rows.append([cb(t("Удалить", "O‘chirish") + f" №{i}", f"del:{r['id']}")])
    rows.append(
        ([cb("←", f"page:{page - 1}")] if page else [])
        + ([cb("→", f"page:{page + 1}")] if len(entries) > (page + 1) * 6 else [])
    )
    if entries:
        rows.append([cb(t("Очистить всё", "Hammasini tozalash"), "clear")])
    lines.append(t("Настройки — /privacy", "Sozlamalar — /privacy"))
    await message.answer(
        "\n".join(lines),
        reply_markup=keyboard(*rows, app_row(lang_index)) if entries or app_row(lang_index) else None,
    )


@dp.message(Command(*commands))
async def command(m: Message):
    uid, p, lang_index, t = context(m)
    if not storage.allow("commands:" + uid, 40):
        return
    cmd = m.text.split()[0].split("@")[0][1:]
    if cmd == "history":
        return await history(m, uid, lang_index, t)
    if cmd == "privacy":
        return await privacy(m, p, lang_index, t)
    if cmd == "language":
        return await m.answer(
            "Язык / Til", reply_markup=keyboard([cb("Русский", "lang:ru"), cb("O‘zbekcha", "lang:uz")])
        )
    if cmd == "app":
        return await m.answer(
            commands["app"][lang_index]
            if app_row(lang_index)
            else t("Адрес Mini App ещё не настроен.", "Mini App manzili sozlanmagan."),
            reply_markup=keyboard(app_row(lang_index)) if app_row(lang_index) else None,
        )
    await m.answer(
        t(
            "ISHONCH · Пришлите ссылку, сообщение, пересылку или скриншот прямо сюда. Можно отправить несколько ссылок. Не отправляйте настоящие пароли, коды и реквизиты.\n\nАнализ идёт на сервере без открытия сайтов. Индекс 0–100 — ориентир, возможны ошибки.\n/language · /privacy · /history",
            "ISHONCH · Havola, xabar, boshqa chatdan xabar yoki skrinshot yuboring. Bir nechta havola ham mumkin. Haqiqiy parol, kod va rekvizitlarni yubormang.\n\nTahlil serverda saytlarni ochmasdan bajariladi. 0–100 indeksi taxminiy, xato bo‘lishi mumkin.\n/language · /privacy · /history",
        ),
        reply_markup=keyboard(
            app_row(lang_index),
            [cb("RU / UZ", "language"), cb(commands["privacy"][lang_index], "privacy")],
        ),
    )


@dp.callback_query()
async def callback(q: CallbackQuery):
    uid, p, lang_index, t = context(q)
    if not storage.allow("commands:" + uid, 40):
        return await q.answer(t("Повторите позже", "Keyinroq urinib ko‘ring"))
    m = q.message
    key, _, v = q.data.partition(":")
    await q.answer()
    if key == "language":
        return await m.answer(
            "Язык / Til", reply_markup=keyboard([cb("Русский", "lang:ru"), cb("O‘zbekcha", "lang:uz")])
        )
    if key == "lang" and v in ("ru", "uz"):
        storage.prefs(uid, lang=v)
        return await m.answer("Язык изменён" if v == "ru" else "Til o‘zgartirildi")
    if key in ("history", "cloud") and v in ("0", "1"):
        p = storage.prefs(uid, **{key: v == "1"})
        return await privacy(m, p, lang_index, t)
    if key == "privacy":
        return await privacy(m, p, lang_index, t)
    if key == "clear":
        return await m.answer(
            t("Удалить всю историю?", "Butun tarix o‘chirilsinmi?"),
            reply_markup=keyboard(
                [cb(t("Да", "Ha"), "erase"), cb(t("Отмена", "Bekor qilish"), "page:0")]
            ),
        )
    if key in ("del", "page", "erase"):
        if key != "page":
            storage.remove(uid, int(v) if key == "del" else None)
        return await history(m, uid, lang_index, t, int(v) if key == "page" else 0)
    if key == "report":
        try:
            service.report(uid, v)
            await m.answer(t("Отзыв принят без исходного текста.", "Fikr matnsiz qabul qilindi."))
        except ValueError:
            await m.answer(t("Повторите проверку.", "Tekshiruvni takrorlang."))
    if key == "more":
        await m.answer(locale.errors["empty"][lang_index])
    if key == "protect":
        await m.answer("\n\n".join(locale.advice[i][lang_index] for i in ("bank", "telegram", "money")))
    if key == "detail":
        phrases = list(locale.signals.values())
        items = [
            phrases[string.ascii_letters.index(i)][lang_index]
            for i in v
            if i in string.ascii_letters[: len(phrases)]
        ]
        await m.answer(
            t(
                "Индекс складывается из признаков, а не показывает вероятность. 0–29 — низкий, 30–69 — средний, 70–100 — высокий. Сайты не открывались.",
                "Indeks ehtimollik emas, belgilar yig‘indisi. 0–29 past, 30–69 o‘rta, 70–100 yuqori. Saytlar ochilmadi.",
            )
            + "\n\n"
            + "\n".join("• " + item for item in items)
        )


def render(r, lang_index, t):
    level = r["level"]
    dot = {"low": "🟢", "medium": "🟠", "high": "🔴"}[level]
    lines = [
        f"{dot} {locale.levels[level][lang_index]} — {r['score']}/100",
        r["category"][lang_index],
        "",
        t("Обнаруженные признаки", "Aniqlangan belgilar"),
    ]
    lines.extend("• " + s[lang_index] for s in r["signals"][:4])
    if r["links"]:
        domains = list(dict.fromkeys(link["domain"].replace(".", "[.]") for link in r["links"]))
        lines.append(t("Домены", "Domenlar") + " · " + ", ".join(domains)[:1400])
    lines += ["", t("Рекомендация", "Tavsiya"), r["advice"][lang_index], ""]
    lines.append(t("Индекс риска, не вероятность.", "Xavf indeksi, ehtimollik emas."))
    if "ok" not in (r["ai"], r["reputation"]):
        lines.append(t("Локальный анализ на сервере.", "Serverda mahalliy tahlil."))
    for name, status in (("OpenAI", r["ai"]), ("Google Safe Browsing", r["reputation"])):
        if status != "off":
            lines.append(name + (" ✓" if status == "ok" else t(" недоступен", " ishlamadi")))
    keys = list(locale.signals.values())
    details = "".join(string.ascii_letters[keys.index(s)] for s in r["signals"])
    return "\n".join(lines), keyboard(
        [cb(t("Подробный анализ", "Batafsil tahlil"), "detail:" + details)],
        [
            cb(t("Проверить ещё", "Yana tekshirish"), "more"),
            cb(t("Как защититься", "Himoyalanish"), "protect"),
        ],
        app_row(lang_index),
        [cb(t("Сообщить об ошибке", "Xato haqida xabar"), "report:" + r["report"])],
    )


@dp.message()
async def check(m: Message, bot: Bot):
    uid, p, lang_index, t = context(m)
    if not storage.allow(uid):
        return await m.answer(t("Повторите через минуту.", "Bir daqiqadan keyin takrorlang."))
    text = m.text or m.caption or ""
    hidden = [
        (e.extract_from(text), e.url)
        for e in (m.entities or m.caption_entities or [])
        if e.type == "text_link" and e.url
    ]
    photo = m.photo[-1] if m.photo else m.document
    data = None
    try:
        if photo:
            if not photo.file_size or photo.file_size > LIMIT:
                raise ValueError("413")
            buffer = io.BytesIO()
            await bot.download(photo, destination=buffer)
            data = buffer.getvalue()
        async for event in service.analyze(uid, text, data, hidden):
            if "result" in event:
                body, buttons = render(event["result"], lang_index, t)
                return await m.answer(body, reply_markup=buttons)
    except Exception as exc:
        await m.answer(
            locale.errors.get(str(exc), ("Повторите позже.", "Keyinroq urinib ko‘ring."))[lang_index]
        )


def make_bot():
    return Bot(
        cfg.bot_token, default=DefaultBotProperties(link_preview=LinkPreviewOptions(is_disabled=True))
    )


async def configure(bot):
    for lang_index, lang in enumerate((None, "uz")):
        await bot.set_my_commands(
            [BotCommand(command=k, description=v[lang_index]) for k, v in commands.items()],
            language_code=lang,
        )
    if cfg.app_url.startswith("https://"):
        current = await bot.get_chat_menu_button()
        if not isinstance(current, MenuButtonWebApp) or current.web_app.url != mini_app().url:
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="Открыть ISHONCH", web_app=mini_app())
            )


async def run():
    logging.disable(logging.CRITICAL)
    if cfg.webhook_enabled:
        raise SystemExit("Webhook mode is active. Run the API only.")
    if not cfg.bot_token:
        raise SystemExit("Set BOT_TOKEN in .env")
    storage.init()
    async with make_bot() as bot:
        if (await bot.get_webhook_info()).url:
            raise SystemExit("Webhook already registered, polling disabled.")
        await configure(bot)
        await dp.start_polling(bot, handle_signals=True)


if __name__ == "__main__":
    asyncio.run(run())
