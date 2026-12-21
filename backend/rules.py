import re

from .links import HIDDEN

WEIGHTS = dict(
    otp=79,
    card=76,
    bank=38,
    pressure=19,
    secret=28,
    money=38,
    prize=36,
    invest=58,
    pyramid=42,
    job=39,
    delivery=34,
    telegram=38,
    login=33,
    short=36,
    brand=72,
    mask=71,
    chars=35,
    http=12,
    path=25,
    ip=38,
    invalid=40,
    reputation=95,
    ai=40,
)
PATTERNS = {
    "pressure": r"срочн\w*|немедленно|последний шанс|через \d+ минут\w*|shoshil\w*|zudlik bilan|hoziroq|tezda|тез[дг]а|зудлик билан|дарҳол",
    "secret": r"никому не говор\w*|не звони\w*|hech kimga aytma\w*|ҳеч кимга айтма\w*",
    "bank": r"(?:карт\w*|kart\w*|сч[её]т\w*|аккаунт\w*).{0,26}(?:блок\w*|заблок\w*|blok\w*|muzlat\w*)|подозрительная операц\w*",
    "money": r"перевед\w* (?:мне |срочно )?(?:деньги|сум\w*|\d+)|переведи\b|предоплат\w*|внесите взнос|оплатите (?:сбор|комиссию|доставку)|oldindan (?:to.lov|pul)|pul (?:yubor|o.tkaz)(?:ing|ib ber|gin)?\b|олдиндан (?:тўлов|пул)|пул (?:юбор|ўтказ)(?:инг|иб бер|гин)?\b",
    "prize": r"вы (?:стали победителем|выиграли)|ваш выигрыш|заберите (?:приз|подарок)|ютдингиз|yutdingiz|sovrin sohibi",
    "invest": r"(?:гарант\w*|kafolat\w*|кафолат\w*).{0,22}(?:доход|прибыл|daromad|даромад|foyda)\w*|\d+ ?% (?:в день|в неделю|kuniga|кунига)|удвоим вклад",
    "login": r"подтвердите (?:личность|аккаунт|данные)|обновите данные|войдите в аккаунт|введите пароль|parol\w* kiriting|парол\w* киритинг|tasdiqlash uchun|аккаунтингизни тасдиқланг|shaxsingizni tasdiqlang",
}
CREDENTIAL = r"(?:sms|смс)[ -]?[kк][oо0][дdaа]\w*|код\w*|kod\w*|otp\b|парол\w*|parol\w*"
REQUEST = r"\b(?:сообщи(?:те)?|назов\w*|пришл\w*|отправь\w*|введ\w*|продикту\w*|скинь\w*|перешли|ayt(?:ing|ib ber\w*)?|yubor(?:ing)?|kiriting|беринг|юбор(?:инг)?|айт(?:инг)?|кирит\w*)\b"
CARD = r"(?:данные|номер|реквизиты) (?:вашей )?карт\w*|karta\w* (?:raqam|ma.lumot)\w*|карта\w* рақам\w*|cvv\w*|cvc\w*|пин[ -]?код\w*"
WARNING = r"никому не (?:сообщ|переда|дава)\w*|не (?:сообщайте|называйте|отправляйте|вводите)|hech kimga \w*ma\w*|ҳеч кимга \w*ма\w*"


def text_hits(text, links):
    content = HIDDEN.sub(" ", text)
    result = []

    def find(key, pattern, source=content):
        for m in re.finditer(pattern, source, re.IGNORECASE):
            result.append((key, m.start(), m.end()))

    for key, pattern in PATTERNS.items():
        find(key, pattern)
    if links:
        find("money", r"оплатите\b|оплата за доставку|to.lovni amalga oshiring|тўлов қилинг|to.lang\b")
        find("login", r"авторизуйтесь|войдите по ссылке|akkauntga kiring|тизимга киринг")
    clean = re.sub(WARNING, lambda m: " " * len(m.group()), content, flags=re.IGNORECASE)
    for key, pattern in (("otp", CREDENTIAL), ("card", CARD)):
        find(
            key,
            rf"(?:{REQUEST})[^.!?\n]{{0,48}}?(?:{pattern})|(?:{pattern})[^.!?\n]{{0,45}}?(?:{REQUEST})",
            clean,
        )
    if re.search(r"\b(?:cvv|cvc)\b", clean, re.IGNORECASE) and not re.search(
        WARNING, content, re.IGNORECASE
    ):
        find("card", r"\b(?:cvv|cvc)\b")
    tags = {k for k, *_ in result}
    if tags & {"otp", "money", "card", "login"}:
        find("job", r"работ\w*|ваканси\w*|vakansiya|ish(?:ga|ni|lash)|ишга")
        find("delivery", r"доставк\w*|посылк\w*|yetkazib berish|етказиб бериш|курьер")
        find("telegram", r"telegram|телеграм\w*")
    if links and "prize" in tags:
        find("login", r"получите|заберите|oling|олинг")
    if tags & {"invest", "money"}:
        find("pyramid", r"приглас\w*|привлеки\w*|taklif qil\w*|таклиф қил\w*")
    return result


def classify(tags):
    for key in ("telegram", "pyramid", "job", "delivery", "prize", "invest", "bank", "card", "otp"):
        if key in tags:
            return key
    if tags & {"brand", "mask", "path", "reputation", "chars", "short", "ip", "invalid", "login"}:
        return "phish"
    if tags & {"money", "secret"}:
        return "social"
    return "pressure" if "pressure" in tags else "unknown"
