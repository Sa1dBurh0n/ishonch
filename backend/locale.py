categories = {
    "unknown": ("Схема не определена", "Sxema aniqlanmadi"),
    "phish": ("Возможный фишинг", "Fishing ehtimoli"),
    "bank": ("Имитация уведомления банка", "Soxta bank xabari"),
    "otp": ("Запрос кода подтверждения", "Tasdiqlash kodi so‘rovi"),
    "card": ("Запрос данных карты", "Karta ma’lumotlari so‘rovi"),
    "prize": ("Подозрительный розыгрыш", "Shubhali yutuq"),
    "invest": ("Сомнительные инвестиции", "Shubhali sarmoya"),
    "pyramid": ("Признаки финансовой пирамиды", "Moliyaviy piramida belgilari"),
    "job": ("Подозрительная вакансия", "Shubhali vakansiya"),
    "delivery": ("Имитация доставки", "Soxta yetkazib berish"),
    "telegram": ("Возможный угон Telegram", "Telegram akkauntini egallash xavfi"),
    "pressure": ("Психологическое давление", "Ruhiy bosim"),
    "social": ("Социальная инженерия", "Ijtimoiy muhandislik"),
}
signals = {
    "none": (
        "Явных признаков обмана не найдено. Это не гарантирует безопасность.",
        "Aniq firibgarlik belgilari topilmadi. Bu xavfsizlik kafolati emas.",
    ),
    "otp": (
        "Просят код, который может подтвердить вход или перевод.",
        "Kirish yoki pul o‘tkazmasini tasdiqlovchi kod so‘ralmoqda.",
    ),
    "card": (
        "Запрашивают реквизиты карты или защитный код.",
        "Karta ma’lumotlari yoki himoya kodi so‘ralmoqda.",
    ),
    "bank": (
        "Угроза блокировки может вынудить действовать поспешно.",
        "Bloklash tahdidi shoshilinch qarorga undaydi.",
    ),
    "pressure": (
        "Торопят и не оставляют времени на проверку.",
        "Tekshirishga vaqt bermay shoshirishmoqda.",
    ),
    "secret": (
        "Просят действовать втайне или не звонить.",
        "Sir saqlashni yoki qo‘ng‘iroq qilmaslikni so‘rashmoqda.",
    ),
    "money": (
        "Просят перевести деньги или внести предоплату.",
        "Pul o‘tkazish yoki oldindan to‘lash so‘ralmoqda.",
    ),
    "prize": ("Обещают неожиданный выигрыш.", "Kutilmagan sovrin va’da qilinmoqda."),
    "invest": (
        "Обещают гарантированный или необычно высокий доход.",
        "Kafolatlangan yoki juda yuqori foyda va’da qilinmoqda.",
    ),
    "pyramid": (
        "Доход связывают с приглашением других людей.",
        "Daromad boshqa odamlarni taklif qilishga bog‘langan.",
    ),
    "job": (
        "За трудоустройство требуют деньги или личные данные.",
        "Ishga kirish uchun pul yoki shaxsiy ma’lumot talab qilinmoqda.",
    ),
    "delivery": (
        "Под видом доставки запрашивают оплату или данные.",
        "Yetkazib berish bahonasida pul yoki ma’lumot so‘ralmoqda.",
    ),
    "telegram": (
        "Предложение связано со входом в Telegram или передачей кода.",
        "Taklif Telegramga kirish yoki kod yuborishga bog‘liq.",
    ),
    "login": (
        "Предлагают подтвердить личность или войти по ссылке.",
        "Shaxsni tasdiqlash yoki havola orqali kirish taklif qilingan.",
    ),
    "short": ("Сокращённый адрес скрывает конечный сайт.", "Qisqa havola yakuniy saytni yashiradi."),
    "brand": (
        "В домене есть имитация названия сервиса. Проверьте адрес вручную.",
        "Domen xizmat nomiga taqlid qiladi. Manzilni tekshiring.",
    ),
    "mask": (
        "Видимый адрес отличается от цели или в ссылке скрыт другой адрес.",
        "Ko‘rinadigan manzil asl havoladan farq qiladi yoki boshqa manzil yashirilgan.",
    ),
    "chars": (
        "В адресе смешаны алфавиты или есть необычные символы.",
        "Manzilda turli alifbolar yoki noodatiy belgilar bor.",
    ),
    "http": ("Указан HTTP без шифрования соединения.", "HTTP ulanishi shifrlanmagan."),
    "path": (
        "В адресе есть запрос входа, проверки или оплаты.",
        "Manzilda kirish, tekshirish yoki to‘lov so‘rovi bor.",
    ),
    "ip": ("Вместо имени сайта указан IP-адрес.", "Sayt nomi o‘rniga IP manzil berilgan."),
    "invalid": ("Адрес не удалось надёжно разобрать.", "Manzilni ishonchli tahlil qilib bo‘lmadi."),
    "reputation": (
        "Google Safe Browsing сообщает о возможной угрозе на домене.",
        "Google Safe Browsing domenda ehtimoliy xavf haqida ogohlantiradi.",
    ),
    "ai": (
        "OpenAI также отметил подозрительный контекст. Возможна ошибка.",
        "OpenAI shubhali kontekstni qayd etdi. Xato bo‘lishi mumkin.",
    ),
}
advice = {
    "low": (
        "Проверьте отправителя независимо. Открывайте сервис через знакомое приложение.",
        "Jo‘natuvchini mustaqil tekshiring. Xizmatni tanish ilovadan oching.",
    ),
    "default": (
        "Не переходите по ссылкам и не переводите деньги. Свяжитесь с отправителем по известному вам номеру.",
        "Havolani ochmang, pul yubormang. Jo‘natuvchiga tanish raqamdan bog‘laning.",
    ),
    "bank": (
        "Не открывайте ссылку. Не сообщайте коды и данные карты. Если уже передали их, срочно свяжитесь с банком по номеру на карте.",
        "Havolani ochmang. Kod va karta ma’lumotlarini bermang. Bergan bo‘lsangiz, kartadagi raqam orqali darhol bankka murojaat qiling.",
    ),
    "telegram": (
        "Никому не передавайте код. Проверьте активные сеансы в настройках Telegram и завершите незнакомые.",
        "Kodni bermang. Telegram sozlamalarida faol seanslarni tekshiring va noma’lumlarini tugating.",
    ),
    "money": (
        "Не вносите предоплату и не привлекайте знакомых. Проверьте предложение через независимый источник.",
        "Oldindan pul to‘lamang, tanishlarni jalb qilmang. Taklifni mustaqil manbadan tekshiring.",
    ),
}
levels = {
    "low": ("Низкий риск", "Past xavf"),
    "medium": ("Средний риск", "O‘rtacha xavf"),
    "high": ("Высокий риск", "Yuqori xavf"),
}
errors = {
    "ocr": (
        "Не удалось прочитать текст. Пришлите его сообщением.",
        "Matn o‘qilmadi. Xabar qilib yuboring.",
    ),
    "image": ("Пришлите JPG, PNG или WebP до 12 Мп.", "12 MP gacha JPG, PNG yoki WebP yuboring."),
    "empty": ("Отправьте текст, ссылку или скриншот.", "Matn, havola yoki skrinshot yuboring."),
    "links": ("До 20 ссылок за раз.", "Bir martada 20 tagacha havola."),
    "413": ("До 6 МБ и 8000 символов.", "6 MB va 8000 belgigacha."),
}
