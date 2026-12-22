import asyncio
from unittest.mock import AsyncMock

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.types import LinkPreviewOptions, Update

from backend import bot, storage
from backend.config import cfg, digest


def test_telegram_dispatch(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "db_path", tmp_path / "telegram.sqlite")
    monkeypatch.setattr(cfg, "app_url", "https://ishonch.example")
    monkeypatch.setattr(cfg, "openai_api_key", "")
    monkeypatch.setattr(cfg, "google_api_key", "")
    storage.init()

    async def exercise():
        outbound = AsyncMock(return_value=True)
        client = Bot(
            "123456:test",
            session=outbound,
            default=DefaultBotProperties(link_preview=LinkPreviewOptions(is_disabled=True)),
        )
        person = {"id": 77, "first_name": "Demo", "is_bot": False}
        meta = {
            "message_id": 1,
            "chat": {"id": 77, "type": "private"},
            "date": 1700000000,
            "from": person,
        }

        async def emit(payload):
            event = Update.model_validate({"update_id": 10, **payload}, context={"bot": client})
            before = outbound.await_count
            await bot.dp.feed_update(client, event)
            assert outbound.await_count > before
            return outbound.await_args.args[1]

        async def click(data):
            return await emit(
                {
                    "callback_query": {
                        "id": "q",
                        "from": person,
                        "chat_instance": "tg",
                        "data": data,
                        "message": {**meta, "text": "ISHONCH"},
                    }
                }
            )

        for cmd in bot.commands:
            response = await emit({"message": {**meta, "text": "/" + cmd}})
            assert response.text
        await click("history:1")
        await click("lang:uz")
        result = await emit(
            {
                "message": {
                    **meta,
                    "text": "payme.uz",
                    "entities": [
                        {"type": "text_link", "offset": 0, "length": 8, "url": "https://other.example/"}
                    ],
                    "forward_origin": {
                        "type": "hidden_user",
                        "sender_user_name": "example",
                        "date": 1700000000,
                    },
                }
            }
        )
        assert "Yuqori xavf" in result.text
        for row in result.reply_markup.inline_keyboard:
            for button in row:
                if button.callback_data:
                    assert (await click(button.callback_data)).text
                else:
                    assert button.web_app.url == cfg.app_url + "/"
        assert len(storage.history(digest("tg:77"))) == 1
        await click("clear")
        await click("erase")
        assert not storage.history(digest("tg:77"))

    asyncio.run(exercise())


def test_menu_survives_restart(monkeypatch):
    monkeypatch.setattr(cfg, "app_url", "https://ishonch.example")
    client = AsyncMock()
    asyncio.run(bot.configure(client))
    menu = client.set_chat_menu_button.await_args.kwargs["menu_button"]
    assert menu.web_app.url == "https://ishonch.example/"
    client.get_chat_menu_button.return_value = menu
    asyncio.run(bot.configure(client))
    client.set_chat_menu_button.assert_awaited_once()
