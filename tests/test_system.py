import ast
import asyncio
import hashlib
import hmac
import io
import json
import time
import uuid
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from backend import bot, cloud, locale, service, storage
from backend.config import ROOT, cfg, digest, telegram_user
from backend.links import inspect_urls
from backend.main import app


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "db_path", tmp_path / "test.sqlite")
    for setting in ("bot_token", "openai_api_key", "google_api_key"):
        monkeypatch.setattr(cfg, setting, "")
    monkeypatch.setattr(cfg, "demo_mode", True)
    storage.init()


def scan(text, uid="sample", **kwargs):
    async def run():
        return [event async for event in service.analyze(uid, text, **kwargs)]

    return asyncio.run(run())[-1]["result"]


examples = ast.literal_eval(
    (ROOT / "frontend/src/examples.ts").read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
)


@pytest.mark.parametrize("idx", range(15))
def test_examples(idx):
    r = scan(examples[idx][2])
    print(idx + 1, r["score"], r["category"][0])
    if idx in (3, 4, 8, 10, 14):
        assert r["score"] == 0
    else:
        assert r["score"] >= 60
        assert r["marks"]


@pytest.mark.parametrize(
    "name",
    [
        "Uzcard",
        "HUMO",
        "Click",
        "Payme",
        "Uzum",
        "OLX Uzbekistan",
        "MyGov",
        "https://payme.uz",
        "https://my.gov.uz",
    ],
)
def test_names(name):
    assert scan(name)["score"] == 0


def test_domains():
    assert scan("[payme.uz](https://other.example)")["level"] == "high"
    assert scan("Код подтверждения отправлен в сообщении")["score"] == 0
    assert scan("Посылка задержана. Оплатите доставку https://test.example")["level"] == "high"
    assert scan("СМС кодни юборинг")["level"] == "high"
    links, hits = inspect_urls(
        "http://payme.uz@bad.example https://bit.ly/a https://paymе.uz https://www.bbc.co.uk"
    )
    assert links[0]["domain"] == "bad.example"
    assert links[-1]["domain"] == "bbc.co.uk"
    assert {"mask", "short", "brand", "chars"} <= {x[0] for x in hits}
    assert (
        scan("https://payme.uz", hidden=[("https://payme.uz", "https://other.example")])["level"]
        == "high"
    )
    assert scan("https://pаyme.uz")["level"] == "high"
    assert scan("https://click.uz.example.com")["level"] == "high"
    with pytest.raises(ValueError):
        scan("http://x.test " * 21)


def test_storage():
    assert not storage.prefs("a")["history"]
    scan("Секретная фраза", "a")
    assert storage.history("a") == []
    storage.prefs("a", history=True)
    result = scan("Секретная фраза", "a")
    row = storage.history("a")[0]
    assert "Секретная" not in str(row)
    storage.remove("b", row["id"])
    assert len(storage.history("a")) == 1
    service.report("a", result["report"])
    with pytest.raises(ValueError):
        service.report("b", result["report"])
    storage.remove("a")
    assert not storage.history("a")
    assert "Секретная".encode() not in cfg.db_path.read_bytes()


def test_identity(monkeypatch):
    token = "123456:example"
    monkeypatch.setattr(cfg, "bot_token", token)

    def signed(ts):
        d = {"user": '{"id":543}', "auth_date": str(ts)}
        key = hmac.digest(b"WebAppData", token.encode(), "sha256")
        check = "\n".join(k + "=" + v for k, v in sorted(d.items()))
        return urlencode(dict(d, hash=hmac.new(key, check.encode(), hashlib.sha256).hexdigest()))

    data = signed(int(time.time()))
    assert telegram_user(data) == digest("tg:543")
    for invalid in (data.replace("543", "123"), signed(0), data + "&user=fake"):
        with pytest.raises(ValueError):
            telegram_user(invalid)
    client = TestClient(app)
    assert (
        client.get("/api/profile", headers={"authorization": "Demo " + str(uuid.uuid4())}).status_code
        == 401
    )
    assert client.get("/api/profile", headers={"authorization": "tma " + data}).status_code == 200


def test_api():
    client = TestClient(app)
    assert client.get("/api/profile").status_code == 401
    client.headers.update({"authorization": "Demo " + str(uuid.uuid4())})
    assert client.post("/api/settings", json={"history": True, "lang": "uz"}).json()["history"]

    def post():
        return client.post("/api/analyze", files={"text": (None, "👏 Отправьте SMS-код")})

    events = [json.loads(s) for s in post().text.splitlines()]
    assert [e["stage"] for e in events[:-1]] == ["structure", "rules", "advice"]
    r = events[-1]["result"]
    assert r["marks"][0][0] == 3 and r["level"] == "high"
    assert client.post("/api/report", json={"token": r["report"]}).status_code == 200
    for _ in range(14):
        assert post().status_code == 200
    assert post().status_code == 429
    assert len(client.get("/api/profile").json()["rows"]) == 15
    client.delete("/api/history")
    assert not client.get("/api/profile").json()["rows"]


def test_consent(monkeypatch):
    monkeypatch.setattr(cfg, "openai_api_key", "test")
    monkeypatch.setattr(cfg, "google_api_key", "test")
    ai = AsyncMock(side_effect=TimeoutError())
    google = AsyncMock(return_value=True)
    monkeypatch.setattr(cloud, "ask", ai)
    monkeypatch.setattr(cloud, "reputation", google)
    assert scan("https://test.example")["score"] == 0
    ai.assert_not_called()
    google.assert_not_called()
    storage.prefs("sample", cloud=True)
    result = scan("https://test.example")
    assert result["ai"] == "error" and result["level"] == "high"
    masked = cloud.mask(
        "Иван Иванов +998 90 123 45 67 mail@example.org @contact https://domain.example/path/secret код 8822"
    )
    for value in ("Иван", "998", "mail", "example", "@contact", "secret", "8822"):
        assert value not in masked


def test_image():
    font = None
    for family in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(family, 45)
            break
        except OSError:
            pass
    if not font:
        pytest.skip("Cyrillic TTF required")
    pic = Image.new("RGB", (1000, 170), "white")
    ImageDraw.Draw(pic).text((40, 40), "Срочно сообщите SMS-код!", fill="black", font=font)
    buf = io.BytesIO()
    pic.save(buf, "PNG")
    client = TestClient(app, headers={"authorization": "Demo " + str(uuid.uuid4())})
    response = client.post("/api/analyze", files={"image": ("test.png", buf.getvalue(), "image/png")})
    r = json.loads(response.text.splitlines()[-1])["result"]
    assert r["level"] == "high" and r["kind"] == "image"
    with pytest.raises(ValueError):
        scan("", image=b"not an image")


def test_bot(monkeypatch):
    monkeypatch.setattr(cfg, "app_url", "https://local.example")
    m = MagicMock(text=examples[0][2], photo=None, document=None, entities=[], caption_entities=[])
    m.from_user.id = 5
    m.answer = AsyncMock()
    storage.prefs(digest("tg:5"), history=True)
    asyncio.run(bot.check(m, MagicMock()))
    args = m.answer.await_args
    assert "100/100" in args.args[0] and "humo-verify[.]example" in args.args[0]
    assert storage.history(digest("tg:5"))[0]["score"] == 100
    buttons = [b for row in args.kwargs["reply_markup"].inline_keyboard for b in row]
    assert len(buttons) == 5 and all(len((b.callback_data or "").encode()) <= 64 for b in buttons)
    r = scan("Test")
    r["signals"] = list(locale.signals.values())
    _, markup = bot.render(r, 0, lambda a, b: a)
    assert len(markup.inline_keyboard[0][0].callback_data.encode()) <= 64
