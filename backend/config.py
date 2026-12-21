import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qsl

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    bot_token: str = ""
    app_url: str = ""
    app_secret: str = ""
    database_url: str = ""
    webhook_enabled: bool = False
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    google_api_key: str = ""
    db_path: Path = ROOT / "data" / "ishonch.sqlite"
    demo_mode: bool = False

    @property
    def demo(self):
        return not self.bot_token and self.demo_mode


cfg = Config()
if not cfg.app_url:
    cfg.app_url = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
if cfg.webhook_enabled and (not cfg.bot_token or not cfg.app_url.startswith("https://")):
    raise RuntimeError("Webhook requires BOT_TOKEN and HTTPS APP_URL or RENDER_EXTERNAL_URL")
if os.environ.get("RENDER") and not (cfg.webhook_enabled and cfg.database_url):
    raise RuntimeError("Render requires WEBHOOK_ENABLED=true and DATABASE_URL")
if cfg.bot_token and len(cfg.app_secret) < 32:
    raise RuntimeError("Set APP_SECRET (at least 32 random characters)")
secret = cfg.app_secret or secrets.token_hex(32)


def digest(s):
    return hmac.new(secret.encode(), s.encode(), hashlib.sha256).hexdigest()


def telegram_user(data: str):
    if not cfg.bot_token:
        raise ValueError
    items = parse_qsl(data, strict_parsing=True, keep_blank_values=True, max_num_fields=30)
    fields = dict(items)
    if len(items) != len(fields):
        raise ValueError
    given = fields.pop("hash")
    payload = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    key = hmac.digest(b"WebAppData", cfg.bot_token.encode(), "sha256")
    if not hmac.compare_digest(hmac.digest(key, payload.encode(), "sha256").hex(), given):
        raise ValueError
    if not -30 <= time.time() - int(fields["auth_date"]) <= 3600:
        raise ValueError
    return digest("tg:" + str(int(json.loads(fields["user"])["id"])))
