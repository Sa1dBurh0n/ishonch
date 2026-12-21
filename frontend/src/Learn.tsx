import { useState } from "react";
import { Award, BookOpen, MessagesSquare, ChevronDown } from "lucide-react";
import { haptic } from "./api";
const tasks = [
  [
    ["Сотрудник банка просит продиктовать код из SMS.", "Bank xodimi SMS kodini so‘rayapti."],
    ["Назвать код", "Kodni aytish"],
    ["Завершить звонок", "Qo‘ng‘iroqni tugatish"],
    1,
    [
      "Код может подтвердить перевод. Перезвоните по номеру на карте.",
      "Kod pul o‘tkazmasini tasdiqlashi mumkin. Kartadagi raqamga qo‘ng‘iroq qiling.",
    ],
  ],
  [
    ["Пришло уведомление о посылке с просьбой оплатить сбор.", "Posilka uchun yig‘im to‘lash so‘raldi."],
    ["Открыть приложение доставки самостоятельно", "Yetkazib berish ilovasini o‘zim ochaman"],
    ["Оплатить по ссылке", "Havola orqali to‘layman"],
    0,
    [
      "Мошенники копируют страницы доставки. Сверьте заказ в приложении.",
      "Soxta sahifalar asl nusxaga o‘xshaydi. Buyurtmani ilovadan tekshiring.",
    ],
  ],
  [
    [
      "Друг обещает 20% в день за приглашение знакомых.",
      "Do‘stingiz tanishlarni taklif qilsangiz kuniga 20% va’da berdi.",
    ],
    ["Вложить небольшую сумму", "Ozroq pul tikaman"],
    ["Отказаться", "Rad etaman"],
    1,
    [
      "Обещание дохода за привлечение людей характерно для пирамид.",
      "Yangi a’zolar uchun daromad va’dasi piramida belgisi.",
    ],
  ],
  [
    [
      "Привет! Я с нового номера. Очень нужны деньги, можешь перевести?",
      "Salom! Yangi raqamdan yozyapman. Tezda pul kerak, yubora olasanmi?",
    ],
    ["Сначала позвоню на старый номер", "Avval eski raqamingga qo‘ng‘iroq qilaman"],
    ["Конечно, дай карту", "Albatta, kartangni ber"],
    0,
    [
      "Свяжитесь с человеком по знакомому каналу.",
      "Tanishingiz bilan avvalgi aloqa kanali orqali bog‘laning.",
    ],
  ],
  [
    [
      "Не звони, я на встрече! Переведи сейчас, потом объясню.",
      "Qo‘ng‘iroq qilma, majlisdaman! Hozir yubor, keyin tushuntiraman.",
    ],
    ["Хорошо, сейчас", "Mayli, hozir"],
    ["Подожду подтверждения", "Tasdiqlashingni kutaman"],
    1,
    [
      "Давление и запрет на звонок мешают проверить личность.",
      "Shoshirish va qo‘ng‘iroqni taqiqlash shaxsni tekshirishga to‘sqinlik qiladi.",
    ],
  ],
] as const;
export function Learn({ l }: { l: number }) {
  const t = (a: string, b: string) => (l ? b : a);
  const key = "learning-" + (localStorage.ishonchId || "tg");
  const [best, setBest] = useState<number[]>(() => JSON.parse(localStorage.getItem(key) || "[0,0]"));
  const [mode, M] = useState(-1),
    [i, I] = useState(0),
    [pick, P] = useState(-1),
    [score, S] = useState(0);
  const group = mode === 1 ? tasks.slice(3) : tasks.slice(0, 3),
    q = group[i];
  function answer(n: number) {
    haptic();
    P(n);
    const s = score + Number(q[3] === n);
    S(s);
    if (i === group.length - 1 && s > best[mode]) {
      const next = [...best];
      next[mode] = s;
      setBest(next);
      localStorage.setItem(key, JSON.stringify(next));
    }
  }
  const total = best[0] + best[1];
  return (
    <section>
      <h1>{t("Обучение", "Ta’lim")}</h1>
      {mode < 0 ? (
        <>
          <article>
            <Award />
            <h2>
              {t("Цифровая грамотность", "Raqamli savodxonlik")} · {total}/5
            </h2>
            <progress max={5} value={total} />
            <p>
              {total === 5
                ? t("Эксперт", "Mutaxassis")
                : total > 1
                  ? t("Практик", "Amaliyotchi")
                  : t("Новичок", "Boshlovchi")}{" "}
              · {t("Лучшие результаты на устройстве", "Qurilmadagi eng yaxshi natijalar")}
            </p>
            {best[0] === 3 && <strong>✧ {t("Знаток схем", "Sxemalar bilimdoni")} </strong>}
            {best[1] === 2 && <strong>✧ {t("Бдительный собеседник", "Hushyor suhbatdosh")}</strong>}
          </article>
          {[BookOpen, MessagesSquare].map((Icon, n) => (
            <button
              className="panel"
              key={n}
              onClick={() => {
                M(n);
                I(0);
                P(-1);
                S(0);
              }}
            >
              <Icon />
              {n
                ? t("Симуляция переписки", "Suhbat mashqi")
                : t("Сможешь ли ты распознать мошенника?", "Firibgarni taniy olasizmi?")}
              <span className="ml-auto">
                {best[n]}/{n ? 2 : 3}
              </span>
            </button>
          ))}
          <h2>{t("Распространённые схемы", "Keng tarqalgan sxemalar")}</h2>
          {[
            t("Звонок из банка", "Bankdan qo‘ng‘iroq"),
            t("Мнимая доставка", "Soxta yetkazib berish"),
            t("Финансовая пирамида", "Moliyaviy piramida"),
            t("Подмена друга", "Soxta do‘st"),
          ].map((name, n) => (
            <details key={n}>
              <summary>
                {name}
                <ChevronDown />
              </summary>
              <p>
                {tasks[n][0][l]} {tasks[n][4][l]}
              </p>
            </details>
          ))}
        </>
      ) : (
        <article>
          <p>
            {i + 1} / {group.length}
          </p>
          {mode === 1 && <small>{t("Неизвестный номер", "Noma’lum raqam")}</small>}
          <h2 className={mode ? "bubble" : ""}>{q[0][l]}</h2>
          {[0, 1].map((n) => (
            <button
              key={n}
              className={"panel " + (pick === n ? "selected" : "")}
              disabled={pick !== -1}
              onClick={() => answer(n)}
            >
              {n ? q[2][l] : q[1][l]}
            </button>
          ))}
          {pick !== -1 && (
            <>
              <h3>{pick === q[3] ? t("Верно", "To‘g‘ri") : t("Будьте осторожны", "Ehtiyot bo‘ling")}</h3>
              <p>{q[4][l]}</p>
              <button
                className="primary"
                onClick={() => {
                  if (i + 1 === group.length) M(-1);
                  else {
                    I(i + 1);
                    P(-1);
                  }
                }}
              >
                {i + 1 === group.length
                  ? t("Завершить", "Yakunlash") + " · " + score + "/" + group.length
                  : t("Далее", "Keyingi")}
              </button>
            </>
          )}
        </article>
      )}
    </section>
  );
}
