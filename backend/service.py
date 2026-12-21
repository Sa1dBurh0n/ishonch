import hmac
import secrets

from . import cloud, locale, storage
from .config import cfg, digest
from .images import recognize
from .links import URL, inspect_urls
from .rules import WEIGHTS, classify, text_hits


def signed_report(uid, cat, level):
    payload = f"{cat}.{level}.{secrets.token_hex(5)}"
    return payload + "." + digest(uid + payload)[:20]


def report(uid, token):
    cat, level, nonce, mac = token.split(".")
    if not hmac.compare_digest(digest(uid + ".".join([cat, level, nonce]))[:20], mac):
        raise ValueError
    storage.feedback(digest(token), cat, level)


def offsets(text, hits):
    # Python offsets count Unicode codepoints. JS strings use UTF-16 units.
    units = [0]
    for c in text:
        units.append(units[-1] + 1 + (ord(c) > 65535))
    ranges = []
    for _, a, b in sorted(hits, key=lambda h: h[1]):
        if a >= b or b > len(text):
            continue
        if ranges and ranges[-1][1] >= units[a]:
            ranges[-1][1] = max(units[b], ranges[-1][1])
        else:
            ranges.append([units[a], units[b]])
    return ranges


async def analyze(uid, text="", image=None, hidden=()):
    pref = storage.prefs(uid)
    if image is not None:
        yield {"stage": "ocr"}
        text += "\n" + await recognize(image)
    text = text.strip()
    if not text:
        raise ValueError("empty")
    if len(text) > 8000:
        raise ValueError("413")
    yield {"stage": "structure"}
    kind = "image" if image is not None else "url" if URL.fullmatch(text) else "text"
    links, hits = [], []
    ai = rep = "off"
    if URL.search(text) or hidden:
        yield {"stage": "links"}
        links, hits = inspect_urls(text, hidden)
        if links and pref["cloud"] and cfg.google_api_key:
            try:
                if await cloud.reputation(links):
                    hits.append(("reputation", 0, 0))
                rep = "ok"
            except Exception:
                rep = "error"
    yield {"stage": "rules"}
    hits.extend(text_hits(text, links))
    tags = {h[0] for h in hits}
    cat = classify(tags)
    if pref["cloud"] and cfg.openai_api_key:
        yield {"stage": "cloud"}
        try:
            label = await cloud.ask(text)
            if label != "unknown":
                tags.add("ai")
                if cat == "unknown":
                    cat = label
            ai = "ok"
        except Exception:
            ai = "error"
    yield {"stage": "advice"}
    score = min(100, sum(WEIGHTS[k] for k in tags))
    level = "high" if score >= 70 else "medium" if score >= 30 else "low"
    action = (
        "low"
        if level == "low"
        else "telegram"
        if cat == "telegram"
        else "bank"
        if tags & {"otp", "card", "bank"}
        else "money"
        if cat in {"invest", "job", "prize", "pyramid"}
        else "default"
    )
    if pref["history"]:
        storage.save(uid, kind, cat, score, level)
    yield {
        "result": dict(
            score=score,
            kind=kind,
            level=level,
            category=locale.categories[cat],
            signals=[locale.signals[k] for k in sorted(tags, key=lambda k: (-WEIGHTS[k], k)) or ["none"]],
            advice=locale.advice[action],
            text=text,
            marks=offsets(text, hits),
            links=links,
            ai=ai,
            reputation=rep,
            report=signed_report(uid, cat, level),
        )
    }
