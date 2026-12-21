"""Keep automated tests independent of credentials and hosted data."""

import os

for name in ("BOT_TOKEN", "APP_URL", "DATABASE_URL", "OPENAI_API_KEY", "GOOGLE_API_KEY"):
    os.environ[name] = ""
os.environ["WEBHOOK_ENABLED"] = "false"
os.environ.pop("RENDER", None)
