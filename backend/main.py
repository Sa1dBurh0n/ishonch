import asyncio
import hmac
import json
import logging
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from starlette.formparsers import MultiPartParser

from . import service, storage
from .config import ROOT, cfg, digest, telegram_user
from .images import LIMIT
from .locale import errors

logging.disable(logging.INFO)
HOOK = "/telegram/webhook"


@asynccontextmanager
async def lifespan(app):
    await asyncio.to_thread(storage.init)
    if not cfg.webhook_enabled:
        yield
        return
    from .bot import configure, make_bot

    async with make_bot() as client:
        app.state.telegram = client
        try:
            app.state.bot_username = (await client.get_me()).username
            await configure(client)
            await client.set_webhook(
                url=cfg.app_url.rstrip("/") + HOOK,
                secret_token=digest("telegram-webhook"),
                allowed_updates=["message", "callback_query"],
                max_connections=4,
                drop_pending_updates=False,
            )
        except Exception as exc:
            raise RuntimeError("Telegram registration failed: " + type(exc).__name__) from None
        yield


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


@app.get("/healthz")
def health():
    return {
        "status": "ok",
        "webhook": cfg.webhook_enabled,
        "database": "postgres" if cfg.database_url else "sqlite",
    }


@app.get("/api/launch")
def launch():
    return {"bot": getattr(app.state, "bot_username", None) if cfg.webhook_enabled else None}


@app.post(HOOK)
async def telegram(request: Request):
    if not cfg.webhook_enabled:
        raise HTTPException(404)
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not hmac.compare_digest(supplied.encode(), digest("telegram-webhook").encode()):
        raise HTTPException(403)
    from aiogram.types import Update

    from .bot import dp

    client = request.app.state.telegram
    try:
        update = Update.model_validate(await request.json(), context={"bot": client})
    except ValueError:
        raise HTTPException(400) from None
    key = digest(f"update:{update.update_id}")
    if await asyncio.to_thread(storage.begin_delivery, key):
        try:
            await dp.feed_update(client, update)
        except Exception:
            await asyncio.to_thread(storage.retry_delivery, key)
            raise HTTPException(503) from None
    return {"ok": True}


@app.middleware("http")
async def safe(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit() or int(length) > LIMIT + 65536 or "transfer-encoding" in request.headers:
            return JSONResponse({}, 413)
    try:
        response = await call_next(request)
    except Exception:
        return JSONResponse({}, 500)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def identity(request: Request):
    auth = request.headers.get("authorization", "")
    try:
        if cfg.demo and auth.startswith("Demo "):
            uid = digest("demo:" + str(UUID(auth[5:])))
        elif auth.startswith("tma "):
            uid = telegram_user(auth[4:])
        else:
            raise ValueError
    except Exception:
        raise HTTPException(401) from None
    if not storage.allow("api:" + uid, 100):
        raise HTTPException(429)
    return uid


User = Annotated[str, Depends(identity)]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    lang: Literal["ru", "uz"] | None = None
    history: bool | None = None
    cloud: bool | None = None


class Report(BaseModel):
    token: str


@app.get("/api/profile")
def profile(uid: User):
    return dict(
        **storage.prefs(uid),
        demo=cfg.demo,
        ai=bool(cfg.openai_api_key),
        reputation=bool(cfg.google_api_key),
        rows=storage.history(uid),
    )


@app.post("/api/settings")
def settings(uid: User, data: Settings):
    storage.prefs(uid, **data.model_dump(exclude_none=True))
    return profile(uid)


@app.delete("/api/history")
def clear(uid: User):
    storage.remove(uid)
    return {}


@app.delete("/api/history/{entry}")
def delete(uid: User, entry: int):
    storage.remove(uid, entry)
    return {}


@app.post("/api/report")
def feedback(uid: User, data: Report):
    try:
        service.report(uid, data.token)
    except (ValueError, TypeError):
        raise HTTPException(400) from None
    return {}


@app.post("/api/analyze")
async def analyze(uid: User, request: Request):
    if not storage.allow(uid):
        raise HTTPException(429)

    class MemoryForm(MultiPartParser):
        spool_max_size = LIMIT + 65537

    async def bounded_stream():
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > LIMIT + 65536:
                raise HTTPException(413)
            yield chunk

    try:
        form = await MemoryForm(
            request.headers, bounded_stream(), max_files=1, max_fields=1, max_part_size=32768
        ).parse()
        try:
            text = form.get("text", "")
            image = await form["image"].read() if "image" in form else None
            if not isinstance(text, str):
                raise ValueError
        finally:
            await form.close()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400) from None

    async def stream():
        try:
            async for event in service.analyze(uid, text, image):
                yield json.dumps(event, ensure_ascii=False) + "\n"
        except Exception as e:
            yield json.dumps({"error": str(e) if str(e) in errors else "network"}) + "\n"

    return StreamingResponse(
        stream(), media_type="application/x-ndjson", headers={"X-Accel-Buffering": "no"}
    )


dist = ROOT / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
