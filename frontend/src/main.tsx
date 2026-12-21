import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { motion, MotionConfig } from "framer-motion";
import {
  Home,
  History,
  GraduationCap,
  UserRound,
  Sun,
  Moon,
  Globe2,
  ChevronDown,
  Clipboard,
  ImagePlus,
  ScanLine,
  Link2,
  MessageSquareText,
  ScanText,
  ArrowUpRight,
  ArrowRight,
  Trash2,
  Share2,
  Flag,
  Check,
  X,
  LockKeyhole,
  ChevronRight,
  RotateCcw,
  ArrowLeft,
  Camera,
} from "lucide-react";
import "@fontsource-variable/manrope";
import "./style.css";
import { Shield } from "./Shield";
import { Learn } from "./Learn";
import { examples } from "./examples";
import {
  tg,
  user,
  haptic,
  getProfile,
  request,
  send,
  analyze,
  levels,
  kinds,
  steps,
  errors,
  type Result,
  type Profile,
  type Prefs,
} from "./api";

function App() {
  const [botName, setBotName] = useState("");
  const [p, setProfile] = useState<Profile>({
    lang: "ru",
    cloud: false,
    history: false,
    rows: [],
    ai: false,
    reputation: false,
    demo: !tg.initData,
  });
  const [page, go] = useState("home"),
    [theme, setTheme] = useState(localStorage.ishonchTheme || "auto"),
    [system, sys] = useState(tg.colorScheme);
  const [text, edit] = useState(""),
    [file, upload] = useState<File | null>(null),
    [mode, choose] = useState(""),
    [step, stage] = useState("");
  const [completed, record] = useState<string[]>([]);
  const [result, setResult] = useState<Result | null>(null),
    [toast, notify] = useState(""),
    [menu, open] = useState(false);
  const [all, expand] = useState(false),
    [risk, R] = useState(""),
    [kind, K] = useState(""),
    [reported, report] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null),
    picker = useRef<HTMLInputElement>(null),
    timer = useRef(0);
  const l = Number(p.lang === "uz"),
    t = (ru: string, uz: string) => (l ? uz : ru);
  const dark = (theme === "auto" ? system : theme) === "dark";
  function flash(s: string) {
    notify(s);
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => notify(""), 4000);
  }
  function fail(e: unknown) {
    flash((errors[(e as Error).message] || errors.network)[l]);
  }
  function refresh() {
    return getProfile().then(setProfile).catch(fail);
  }
  useEffect(() => {
    tg.ready();
    tg.expand();
    const change = () => sys(tg.colorScheme);
    tg.onEvent("themeChanged", change);
    if (tg.initData) refresh();
    else {
      fetch("/api/launch")
        .then((response) => response.json())
        .then(({ bot }) => {
          if (bot && /^[a-z0-9_]+$/i.test(bot)) setBotName(bot);
          else refresh();
        })
        .catch(fail);
    }
    return () => tg.offEvent("themeChanged", change);
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document.documentElement.lang = p.lang;
    localStorage.ishonchTheme = theme;
    const c = dark ? "#181715" : "#F3F1ED";
    document.querySelector("meta[name=theme-color]")?.setAttribute("content", c);
    if (tg.initData && tg.isVersionAtLeast("6.9")) {
      tg.setHeaderColor(c);
      tg.setBackgroundColor(c);
    }
  }, [dark, theme, p.lang]);
  function navigate(next: string) {
    haptic();
    open(false);
    go(next);
    window.scrollTo(0, 0);
    if (next !== "result") setResult(null);
    if (next === "history" || next === "profile") refresh();
  }
  useEffect(() => {
    if (!tg.initData || !tg.isVersionAtLeast("6.1")) return;
    const back = () => navigate("home");
    if (page !== "home" && !step) tg.BackButton.show().onClick(back);
    else tg.BackButton.hide();
    return () => {
      tg.BackButton.offClick(back);
    };
  }, [page, step]);
  async function save(data: Partial<Prefs>) {
    open(false);
    haptic();
    try {
      setProfile(await send("settings", data));
    } catch (e) {
      fail(e);
    }
  }
  async function erase(id?: number) {
    if (
      !window.confirm(
        t("Удалить без возможности восстановления?", "Qayta tiklab bo‘lmaydi. O‘chirilsinmi?"),
      )
    )
      return;
    try {
      await request("history" + (id ? "/" + id : ""), { method: "DELETE" });
      await refresh();
    } catch (e) {
      fail(e);
    }
  }
  async function run() {
    if (step) return;
    if (!text.trim() && !file) {
      input.current?.focus();
      flash(errors.empty[l]);
      return;
    }
    open(false);
    haptic();
    stage("send");
    record([]);
    window.scrollTo(0, 0);
    try {
      const r = await analyze(text, file, (s) => {
        stage(s);
        record((previous) => [...previous, s]);
      });
      setResult(r);
      report(false);
      edit("");
      upload(null);
      choose("");
      navigate("result");
      refresh();
    } catch (e) {
      fail(e);
    } finally {
      stage("");
    }
  }
  function accept(f?: File) {
    if (!f) return;
    if (f.size > 6 * 1024 * 1024) return flash(errors["413"][l]);
    upload(f);
  }
  async function paste() {
    try {
      const value = await navigator.clipboard.readText();
      if (value.length > 8000) return flash(errors["413"][l]);
      if (!value) throw Error();
      edit(value);
      input.current?.focus();
    } catch {
      input.current?.focus();
      flash(
        t(
          "Нажмите и удерживайте поле, затем выберите «Вставить».",
          "Maydonni bosib turing va «Joylash»ni tanlang.",
        ),
      );
    }
  }
  async function share() {
    if (!result) return;
    const value =
      "ISHONCH · " +
      levels[result.level][l] +
      " · " +
      result.score +
      "/100 · " +
      result.category[l] +
      "\n" +
      result.advice[l];
    try {
      if (navigator.share) await navigator.share({ text: value });
      else {
        await navigator.clipboard.writeText(value);
        flash(t("Результат скопирован", "Natija nusxalandi"));
      }
    } catch (e) {
      if ((e as Error).name !== "AbortError")
        window.prompt(t("Скопируйте результат", "Natijani nusxalang"), value);
    }
  }
  const avatar = user?.photo_url ? (
    <img alt="" src={user.photo_url} />
  ) : (
    user?.first_name?.[0] || <UserRound />
  );
  const titles = [
    t("Главная", "Asosiy"),
    t("История", "Tarix"),
    t("Обучение", "Ta’lim"),
    t("Профиль", "Profil"),
  ];
  const nav = ["home", "history", "learn", "profile"];
  const stats = (
    <article>
      <p>{t("Сохранено проверок", "Saqlangan tekshiruvlar")}</p>
      <div className="stats">
        <strong>{p.rows.length}</strong>
        {Object.entries(levels).map(([k, v]) => (
          <div key={k}>
            <b>{p.rows.filter((r) => r.level === k).length}</b>
            <small>{v[l]}</small>
          </div>
        ))}
      </div>
    </article>
  );
  const langButtons = (
    <div className="switches">
      {(["ru", "uz"] as const).map((a) => (
        <button key={a} className={p.lang === a ? "selected" : ""} onClick={() => save({ lang: a })}>
          {a === "ru" ? "Русский" : "O‘zbekcha"}
        </button>
      ))}
    </div>
  );
  const rows = p.rows
    .filter((r) => page === "home" || ((!risk || risk === r.level) && (!kind || kind === r.kind)))
    .slice(0, page === "home" ? 3 : undefined);
  const list = rows.map((r) => (
    <article className="row" key={r.id}>
      <b className={r.level}>{r.score}</b>
      <div className="flex-1">
        <h3>{r.category[l]}</h3>
        <small>
          {kinds[r.kind][l]} ·{" "}
          {new Date(r.time * 1000).toLocaleString(l ? "uz-UZ" : "ru-RU", {
            dateStyle: "short",
            timeStyle: "short",
          })}
        </small>
      </div>
      <button aria-label={t("Удалить", "O‘chirish")} onClick={() => erase(r.id)}>
        <Trash2 />
      </button>
    </article>
  ));
  const historyToggle = (
    <label>
      {t("Сохранять историю", "Tarixni saqlash")}
      <input type="checkbox" checked={p.history} onChange={() => save({ history: !p.history })} />
    </label>
  );
  const privacy = t(
    "Проверки выполняются на сервере ISHONCH. Тексты и изображения не сохраняются. История содержит только дату, тип, категорию и индекс риска.",
    "Tekshiruv ISHONCH serverida bajariladi. Matn va rasmlar saqlanmaydi. Tarixda faqat sana, tur, toifa va xavf indeksi saqlanadi.",
  );
  const r = result;
  if (botName) {
    return (
      <div className="shell">
        <header>
          <div className="brand">
            <img src="/mark.svg" alt="" />
            ISHONCH
          </div>
          <button className="chip" onClick={() => setProfile({ ...p, lang: l ? "ru" : "uz" })}>
            <Globe2 />
            {l ? "RU" : "UZ"}
          </button>
        </header>
        <main className="center">
          <Shield />
          <h1>{t("Проверьте перед тем, как доверять", "Ishonishdan oldin tekshiring")}</h1>
          <p>
            {t(
              "Отправьте ссылку, текст или скриншот боту. Mini App доступно в меню чата.",
              "Botga havola, matn yoki skrinshot yuboring. Mini App chat menyusida mavjud.",
            )}
          </p>
          <a className="launch" href={"https://t.me/" + botName + "?start=web"}>
            {t("Открыть в Telegram", "Telegramda ochish")} <ArrowUpRight />
          </a>
        </main>
      </div>
    );
  }
  return (
    <MotionConfig reducedMotion="user">
      <div className="shell">
        <header>
          <button className="brand" onClick={() => !step && navigate("home")}>
            <img src="/mark.svg" alt="" />
            ISHONCH
          </button>
          <div className="flex items-center gap-2 relative">
            <button
              className="chip round"
              aria-label={t("Сменить тему", "Mavzuni almashtirish")}
              onClick={() => {
                haptic();
                setTheme(dark ? "light" : "dark");
              }}
            >
              {dark ? <Sun /> : <Moon />}
            </button>
            <button className="chip" disabled={!!step} onClick={() => open(!menu)}>
              <Globe2 />
              {p.lang.toUpperCase()}
              <ChevronDown size={14} />
            </button>
            {menu && <div className="popover">{langButtons}</div>}
            <button
              className="avatar"
              aria-label={titles[3]}
              disabled={!!step}
              onClick={() => navigate("profile")}
            >
              {avatar}
            </button>
          </div>
        </header>
        <motion.main
          key={step ? "scan" : page}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.26 }}
        >
          {step ? (
            <section className="center">
              <Shield active />
              <h1>{t("Проверяем", "Tekshiryapmiz")}</h1>
              <p aria-live="polite">
                {steps[step]?.[l] || t("Отправляем на сервер", "Serverga yuboryapmiz")}
              </p>
              {completed.slice(0, -1).map((s) => (
                <small key={s}>{steps[s][l]} ✓</small>
              ))}
            </section>
          ) : page === "home" ? (
            <>
              <div className="center">
                <Shield />
                <h1>{t("Проверьте перед тем, как доверять", "Ishonishdan oldin tekshiring")}</h1>
                <p>
                  {t(
                    "Проверим ссылку, сообщение или скриншот на признаки мошенничества",
                    "Havola, xabar yoki skrinshotni firibgarlik belgilariga tekshiramiz",
                  )}
                </p>
              </div>
              <div className="composer">
                <textarea
                  ref={input}
                  value={text}
                  maxLength={8000}
                  onChange={(e) => edit(e.target.value)}
                  onPaste={(e) => {
                    if (e.clipboardData.files.length) {
                      e.preventDefault();
                      accept(e.clipboardData.files[0]);
                    }
                  }}
                  placeholder={
                    mode === "url"
                      ? t("Вставьте одну или несколько ссылок…", "Bir yoki bir nechta havola joylang…")
                      : mode === "text"
                        ? t("Вставьте текст сообщения…", "Xabar matnini joylang…")
                        : t("Вставьте ссылку или текст сообщения…", "Havola yoki xabar matnini joylang…")
                  }
                />
                {file && (
                  <button className="attachment" onClick={() => upload(null)}>
                    <Camera />
                    <span className="truncate">{file.name}</span>
                    <X />
                  </button>
                )}
                <div className="tools">
                  <button onClick={paste}>
                    <Clipboard />
                    {t("Вставить", "Joylash")}
                  </button>
                  <i />
                  <button
                    title={t("Загрузить изображение", "Rasm yuklash")}
                    onClick={() => picker.current?.click()}
                  >
                    <ImagePlus />
                    <span>{t("Изображение", "Rasm")}</span>
                  </button>
                  <input
                    hidden
                    type="file"
                    ref={picker}
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => {
                      accept(e.target.files?.[0]);
                      e.target.value = "";
                    }}
                  />
                  <button className="primary ml-auto" onClick={run}>
                    <ScanLine />
                    {t("Проверить", "Tekshirish")}
                  </button>
                </div>
              </div>
              <div className="actions">
                {[Link2, MessageSquareText, ScanText].map((Icon, i) => (
                  <button
                    key={i}
                    onClick={() => {
                      haptic();
                      if (i === 2) return picker.current?.click();
                      choose(i ? "text" : "url");
                      input.current?.focus();
                    }}
                  >
                    <span>
                      <Icon />
                    </span>
                    <div>
                      {t("Проверить", "")}{" "}
                      <strong>
                        {[t("ссылку", "Havola"), t("сообщение", "Xabar"), t("скриншот", "Skrinshot")][i]}
                      </strong>
                      {t("", " tekshirish")}
                    </div>
                    <ArrowUpRight />
                  </button>
                ))}
              </div>
              <button className="notice" onClick={() => navigate("profile")}>
                <LockKeyhole />
                {p.cloud && (p.ai || p.reputation)
                  ? t("Облачная проверка разрешена", "Bulutli tekshiruvga ruxsat berilgan")
                  : t(
                      "Локальный анализ на сервере · Без облачных API",
                      "Serverda mahalliy tahlil · Bulutli APIsiz",
                    )}
              </button>
              <div className="heading">
                <h2>{t("Примеры для проверки", "Tekshiruv namunalari")}</h2>
                <button onClick={() => expand(!all)}>
                  {all ? t("Свернуть", "Yopish") : t("Все 15", "Barchasi · 15")}
                  <ArrowRight />
                </button>
              </div>
              <div className="examples">
                {examples.slice(0, all ? 15 : 3).map(([a, b, v], i) => (
                  <button
                    key={i}
                    onClick={() => {
                      edit(v);
                      upload(null);
                      choose("");
                      input.current?.focus();
                      window.scrollTo({ top: 0, behavior: "smooth" });
                    }}
                  >
                    <h3>{t(a, b)}</h3>
                    <p>{v}</p>
                  </button>
                ))}
              </div>
              <h2>{t("Последние проверки", "Oxirgi tekshiruvlar")}</h2>
              {list.length ? (
                list
              ) : (
                <button className="panel" onClick={() => navigate("history")}>
                  <History />
                  {p.history
                    ? t("История пока пуста", "Tarix hozircha bo‘sh")
                    : t("Сохранение истории отключено", "Tarixni saqlash o‘chiq")}
                  <ChevronRight className="ml-auto" />
                </button>
              )}
            </>
          ) : page === "history" ? (
            <section>
              <h1>{titles[1]}</h1>
              {stats}
              <article>
                <p>{privacy}</p>
                {historyToggle}
              </article>
              <div className="flex gap-2">
                {[levels, kinds].map((group, i) => (
                  <select key={i} value={i ? kind : risk} onChange={(e) => (i ? K : R)(e.target.value)}>
                    <option value="">
                      {i ? t("Все типы", "Barcha turlar") : t("Любой риск", "Barcha xavflar")}
                    </option>
                    {Object.entries(group).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v[l]}
                      </option>
                    ))}
                  </select>
                ))}
              </div>
              {list.length ? list : <p className="my-6">{t("Записей нет", "Yozuvlar yo‘q")}</p>}
              {!!p.rows.length && (
                <button className="panel" onClick={() => erase()}>
                  <Trash2 />
                  {t("Очистить всю историю", "Tarixni tozalash")}
                </button>
              )}
            </section>
          ) : page === "learn" ? (
            <Learn l={l} />
          ) : page === "profile" ? (
            <section>
              <h1>{titles[3]}</h1>
              <article className="row">
                <span className="avatar">{avatar}</span>
                <h2>{user?.first_name || t("Гость", "Mehmon")}</h2>
                <small>{p.demo ? t("Деморежим", "Demo") : "Telegram"}</small>
              </article>
              {stats}
              <article>
                <h3>{t("Язык", "Til")}</h3>
                {langButtons}
                <h3>{t("Тема", "Mavzu")}</h3>
                <div className="switches">
                  {["light", "dark", "auto"].map((v, i) => (
                    <button key={v} className={theme === v ? "selected" : ""} onClick={() => setTheme(v)}>
                      {[t("Светлая", "Yorug‘"), t("Тёмная", "Qorong‘i"), "Telegram"][i]}
                    </button>
                  ))}
                </div>
              </article>
              <article>
                <h2>{t("Конфиденциальность", "Maxfiylik")}</h2>
                <p>{privacy}</p>
                {historyToggle}
                <p>
                  {t(
                    "При согласии OpenAI получает текст после автоматической маскировки, которая может пропустить личные данные. Google Safe Browsing получает префиксы хешей доменов. Согласие действует до отключения.",
                    "Rozilik bilan OpenAI avtomatik niqoblangan matnni oladi. Ayrim shaxsiy ma’lumotlar qolishi mumkin. Google Safe Browsing domen xesh prefikslarini oladi. Rozilik o‘chirilguncha amal qiladi.",
                  )}
                </p>
                {p.ai || p.reputation ? (
                  <label>
                    {t("Разрешить облачный анализ", "Bulutli tahlilga roziman")}
                    <input type="checkbox" checked={p.cloud} onChange={() => save({ cloud: !p.cloud })} />
                  </label>
                ) : null}
                <small>
                  OpenAI · {p.ai ? t("доступен", "mavjud") : t("ключ не задан", "kalit yo‘q")} / Google ·{" "}
                  {p.reputation ? t("доступен", "mavjud") : t("ключ не задан", "kalit yo‘q")}
                </small>
              </article>
              <article>
                <h3>ISHONCH · Jamoat xavfsizligi – 2026</h3>
                <p>
                  {t(
                    "Помогаем распознать интернет-мошенничество в Узбекистане. Оценка может ошибаться. Сообщения в чате остаются в Telegram.",
                    "O‘zbekistonda internet firibgarligini aniqlashga yordam beramiz. Baho xato bo‘lishi mumkin. Chatdagi xabarlar Telegramda qoladi.",
                  )}
                </p>
              </article>
            </section>
          ) : (
            r && (
              <section>
                <button onClick={() => navigate("home")}>
                  <ArrowLeft />
                  {titles[0]}
                </button>
                <div className={"center " + r.level}>
                  <div className="meter">
                    <svg viewBox="0 0 120 120">
                      <circle cx="60" cy="60" r="54" stroke="var(--line)" />
                      <motion.circle
                        cx="60"
                        cy="60"
                        r="54"
                        stroke="currentColor"
                        initial={{ pathLength: 0 }}
                        animate={{ pathLength: r.score / 100 }}
                      />
                    </svg>
                    <strong>
                      {r.score}
                      <small>/100</small>
                    </strong>
                  </div>
                  <h1>{levels[r.level][l]}</h1>
                  <h2>{r.category[l]}</h2>
                  <p>
                    {t(
                      "Условный индекс риска. Он не показывает вероятность обмана.",
                      "Shartli xavf indeksi. Bu firibgarlik ehtimoli emas.",
                    )}
                  </p>
                </div>
                <article>
                  <h2>{t("Что делать", "Nima qilish kerak")}</h2>
                  <p>{r.advice[l]}</p>
                </article>
                <article>
                  <h2>{t("Результат анализа", "Tahlil natijasi")}</h2>
                  {r.signals.map((s, i) => (
                    <p key={i}>• {s[l]}</p>
                  ))}
                  {r.links.map(({ host, domain }, i) => (
                    <p key={i} className="domain">
                      {host === domain ? (
                        t("Домен · ", "Domen · ")
                      ) : (
                        <>
                          <bdi>{host}</bdi> →{" "}
                        </>
                      )}
                      <strong>
                        <bdi>{domain}</bdi>
                      </strong>
                    </p>
                  ))}
                  <div className="excerpt">
                    {r.marks.map(([a, b], i) => (
                      <span key={a}>
                        {r.text.slice(i ? r.marks[i - 1][1] : 0, a)}
                        <mark>{r.text.slice(a, b)}</mark>
                      </span>
                    ))}
                    {r.text.slice(r.marks.at(-1)?.[1] || 0)}
                  </div>
                  <small>
                    {t("Правила сервера", "Server qoidalari")}
                    {[
                      ["OpenAI", r.ai],
                      ["Google Safe Browsing", r.reputation],
                    ].map(
                      ([k, v]) =>
                        " · " +
                        k +
                        " " +
                        (v === "ok"
                          ? "✓"
                          : v === "error"
                            ? t("недоступен", "ishlamadi")
                            : t("не использован", "ishlatilmadi")),
                    )}
                  </small>
                </article>
                <details>
                  <summary>
                    {t("Этапы проверки", "Tekshiruv bosqichlari")}
                    <ChevronDown />
                  </summary>
                  {completed.map((s) => (
                    <p key={s}>{steps[s][l]}</p>
                  ))}
                </details>
                <button className="primary w-full" onClick={() => navigate("home")}>
                  <RotateCcw />
                  {t("Проверить ещё", "Yana tekshirish")}
                </button>
                <button className="panel" onClick={share}>
                  <Share2 />
                  {t("Поделиться без исходного текста", "Matnsiz ulashish")}
                </button>
                <button
                  className="panel"
                  disabled={reported}
                  onClick={async () => {
                    try {
                      await send("report", { token: r.report });
                      report(true);
                    } catch (e) {
                      fail(e);
                    }
                  }}
                >
                  {reported ? <Check /> : <Flag />}
                  {reported
                    ? t("Отзыв принят", "Fikr qabul qilindi")
                    : t("Сообщить об ошибке", "Xato haqida xabar")}
                </button>
              </section>
            )
          )}
        </motion.main>
        {toast && (
          <div className="toast" role="alert" onClick={() => notify("")}>
            {toast}
          </div>
        )}
        {!step && (
          <nav>
            {[Home, History, GraduationCap, UserRound].map((Icon, i) => (
              <button
                key={i}
                className={page === nav[i] || (!i && page === "result") ? "selected" : ""}
                onClick={() => navigate(nav[i])}
              >
                <Icon />
                {titles[i]}
              </button>
            ))}
          </nav>
        )}
      </div>
    </MotionConfig>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
