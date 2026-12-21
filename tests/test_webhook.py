from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from backend import bot, storage
from backend.config import cfg, digest
from backend.main import HOOK, app


def test_deliveries(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "db_path", tmp_path / "webhook.sqlite")
    monkeypatch.setattr(cfg, "webhook_enabled", True)
    monkeypatch.setattr(cfg, "bot_token", "123456:test")
    monkeypatch.setattr(cfg, "app_url", "https://ishonch.example")
    fake = AsyncMock()
    fake.get_me.return_value.username = "IshonchGuardBot"
    fake.__aenter__.return_value = fake
    monkeypatch.setattr(bot, "make_bot", lambda: fake)
    dispatch = AsyncMock()
    monkeypatch.setattr(bot.dp, "feed_update", dispatch)
    with TestClient(app) as client:
        fake.set_webhook.assert_awaited_once()
        assert fake.set_webhook.await_args.kwargs["url"] == cfg.app_url + HOOK
        assert client.get("/healthz").json()["webhook"]
        assert client.get("/api/launch").json()["bot"] == "IshonchGuardBot"
        assert client.post(HOOK, json={"update_id": 1}).status_code == 403
        client.headers["X-Telegram-Bot-Api-Secret-Token"] = digest("telegram-webhook")
        assert client.post(HOOK, json={}).status_code == 400
        assert client.post(HOOK, json={"update_id": 1}).status_code == 200
        assert client.post(HOOK, json={"update_id": 1}).status_code == 200
        assert dispatch.await_count == 1
        dispatch.side_effect = TimeoutError()
        assert client.post(HOOK, json={"update_id": 2}).status_code == 503
        dispatch.side_effect = None
        assert client.post(HOOK, json={"update_id": 2}).status_code == 200
        assert dispatch.await_count == 3
        assert not storage.begin_delivery(digest("update:2"))
