import asyncio
import io
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

LIMIT = 6 * 1024 * 1024
gate = asyncio.Semaphore(1)


def read(data):
    if len(data) > LIMIT:
        raise ValueError("413")
    try:
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as img:
            if img.width * img.height > 12_000_000 or getattr(img, "is_animated", False):
                raise ValueError
            im = ImageOps.exif_transpose(img).convert("L")
            im.thumbnail((2300, 2300))
            im = ImageOps.autocontrast(im)
            out = io.BytesIO()
            im.save(out, "PNG")
    except Exception:
        raise ValueError("image") from None
    try:
        response = subprocess.run(
            ["node", str(Path(__file__).with_name("ocr.cjs"))],
            input=out.getvalue(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=35,
        )
        text = response.stdout.decode().strip()
        if len(text) < 3:
            raise ValueError
        return text
    except Exception:
        raise ValueError("ocr") from None


async def recognize(data):
    async with gate:
        return await asyncio.to_thread(read, data)
