import ipaddress
import re
from urllib.parse import unquote, urlsplit

import idna
import tldextract

extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)
HIDDEN = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
URL = re.compile(r"""(?ix)
(?<![\w@])(?:https?://[^\s<>"'()\[\]]+|
(?:[\w\u200b-\u200f%-]{1,63}[.。．]){1,12}(?:[a-zа-я]{2,24}|xn--[\w-]+)
(?::\d{1,5})?(?:[/?#][^\s<>"'()\[\]]*)?)""")
SHORT = {
    "bit.ly",
    "t.co",
    "tinyurl.com",
    "is.gd",
    "cutt.ly",
    "clck.ru",
    "goo.gl",
    "shorturl.at",
    "rb.gy",
    "ow.ly",
    "rebrand.ly",
    "t.ly",
}
BRANDS = {
    "uzcard": {"uzcard.uz"},
    "humo": {"humocard.uz", "humo.uz"},
    "click": {"click.uz"},
    "payme": {"payme.uz"},
    "uzum": {"uzum.uz"},
    "olx": {"olx.uz", "olx.com"},
    "mygov": {"gov.uz", "mygov.uz"},
    "telegram": {"telegram.org", "telegram.me", "t.me"},
}
MIRROR = str.maketrans(
    {
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "х": "x",
        "і": "i",
        "у": "y",
        "к": "k",
        "м": "m",
        "т": "t",
        "0": "o",
        "1": "l",
        "3": "e",
        "ӏ": "l",
        "ɑ": "a",
    }
)


def similar(a, b):
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b):
        a, b = b, a
    return len(b) == len(a) + 1 and any(b[:i] + b[i + 1 :] == a for i in range(len(b)))


def parse(raw):
    value = HIDDEN.sub("", raw).replace("\\", "/")
    url = urlsplit(value if "://" in value else "//" + value)
    if not url.hostname or len(url.hostname) > 253:
        raise ValueError
    host = unquote(url.hostname).rstrip(".")
    flags = set()
    if HIDDEN.search(raw) or "%" in (url.hostname or "") or "\\" in raw:
        flags.add("chars")
    if url.username is not None or re.search(r"https?://", unquote(url.query), re.IGNORECASE):
        flags.add("mask")
    if url.scheme == "http":
        flags.add("http")
    try:
        ipaddress.ip_address(host)
        flags.add("ip")
        return host, host, flags
    except ValueError:
        pass
    host = idna.encode(host, uts46=True).decode()
    readable = idna.decode(host)
    info = extract(host)
    domain = info.top_domain_under_public_suffix or ".".join(host.split(".")[-2:])
    if "." not in domain:
        flags.add("invalid")
    if "xn--" in host or re.search(r"[а-я]", readable) and re.search("[a-z]", readable):
        flags.add("chars")
    if domain in SHORT or host in SHORT:
        flags.add("short")
    labels = readable.translate(MIRROR).split(".")
    compact = "".join(labels[:-1]).replace("-", "")
    if not any(domain in valid for valid in BRANDS.values()):
        for brand in BRANDS:
            if brand in compact or any(similar(part, brand) for part in labels[:-1] if len(part) >= 4):
                flags.add("brand")
                break
        if re.search(
            "login|verify|secure|pay(?:ment)?|refund|bonus|auth|confirm|card",
            unquote(url.path),
            re.IGNORECASE,
        ):
            flags.add("path")
    return host, domain, flags


def inspect_urls(text, hidden=()):
    links = []
    hits = []
    matches = list(URL.finditer(text))
    targets = [(m.group().rstrip(".,!?;:»"), m.start(), m.end(), None) for m in matches]
    # Preserve visible and underlying addresses in Markdown pasted into the Mini App.
    captions = {
        m.start(2): m.group(1)
        for m in re.finditer(r"\[([^\]\n]{1,256})\]\((https?://[^\s()]+)\)", text, re.I)
    }
    for label, href in hidden:
        start = text.find(label)
        targets.append((href, max(0, start), max(0, start) + len(label), label))
    if len(targets) > 20:
        raise ValueError("links")
    for raw, start, end, label in targets:
        try:
            host, domain, flags = parse(raw)
            label = label or captions.get(start)
            if label and (visible := URL.search(label)) and parse(visible.group())[0] != host:
                flags.add("mask")
            links.append(dict(host=host, domain=domain))
        except (ValueError, UnicodeError, idna.IDNAError):
            flags = {"invalid"}
        hits.extend((code, start, end) for code in sorted(flags))
    return links, hits
