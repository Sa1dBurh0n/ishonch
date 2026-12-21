"""Run Playwright with a temporary local demo service, even on Windows."""

import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
with tempfile.TemporaryDirectory() as temp, socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    os.environ.update(
        DEMO_MODE="true",
        WEBHOOK_ENABLED="false",
        DATABASE_URL="",
        BOT_TOKEN="",
        GOOGLE_API_KEY="",
        OPENAI_API_KEY="",
        DB_PATH=str(Path(temp) / "test.sqlite"),
        TEST_PORT=str(port),
    )
    server = uvicorn.Server(uvicorn.Config("backend.main:app", access_log=False))
    worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    worker.start()
    try:
        for _ in range(900):
            if server.started:
                break
            if not worker.is_alive():
                raise RuntimeError("Server did not start")
            time.sleep(0.1)
        if not server.started:
            raise TimeoutError
        result = subprocess.run(
            ["node", "node_modules/@playwright/test/cli.js", "test", *sys.argv[1:]],
            cwd=root / "frontend",
            check=False,
        )
        sys.exit(result.returncode)
    finally:
        server.should_exit = True
        worker.join(timeout=10)
