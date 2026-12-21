import tg from "@twa-dev/sdk";
export { tg };
export const user = tg.initDataUnsafe?.user;
const demo = !tg.initData;
if (demo && !localStorage.ishonchId) localStorage.ishonchId = crypto.randomUUID();
export function haptic() {
  if (!demo && tg.isVersionAtLeast("6.1")) tg.HapticFeedback.selectionChanged();
}
export type Pair = [string, string];
export type Lang = "ru" | "uz";
export type Prefs = { lang: Lang; history: boolean; cloud: boolean };
export type Row = { id: number; score: number; level: string; kind: string; time: number; category: Pair };
export type Profile = Prefs & { ai: boolean; reputation: boolean; rows: Row[]; demo: boolean };
export type Result = Row & {
  signals: Pair[];
  advice: Pair;
  text: string;
  marks: [number, number][];
  links: { host: string; domain: string }[];
  ai: string;
  reputation: string;
  report: string;
};
export async function request(path: string, opts: RequestInit = {}) {
  const res = await fetch("/api/" + path, {
    ...opts,
    headers: {
      Authorization: demo ? "Demo " + localStorage.ishonchId : "tma " + tg.initData,
      ...opts.headers,
    },
  });
  if (!res.ok) throw Error(String(res.status));
  return res;
}
export const getProfile = async () => (await (await request("profile")).json()) as Profile;
export const send = async (path: string, data: unknown) =>
  await (
    await request(path, {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Content-Type": "application/json" },
    })
  ).json();
export async function analyze(
  text: string,
  file: File | null,
  stage: (s: string) => void,
): Promise<Result> {
  const data = new FormData();
  data.append("text", text);
  if (file) data.append("image", file);
  const res = await request("analyze", { method: "POST", body: data });
  const stream = res.body!.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  while (true) {
    const { done, value } = await stream.read();
    if (done) throw Error("network");
    const lines = (pending + value).split("\n");
    pending = lines.pop()!;
    for (const line of lines) {
      const event = JSON.parse(line);
      if (event.error) throw Error(event.error);
      if (event.stage) stage(event.stage);
      if (event.result) return event.result;
    }
  }
}
export const levels: Record<string, Pair> = {
  low: ["Низкий риск", "Past xavf"],
  medium: ["Средний риск", "O‘rtacha xavf"],
  high: ["Высокий риск", "Yuqori xavf"],
};
export const kinds: Record<string, Pair> = {
  url: ["Ссылка", "Havola"],
  text: ["Сообщение", "Xabar"],
  image: ["Изображение", "Rasm"],
};
export const steps: Record<string, Pair> = {
  ocr: ["Распознаём текст", "Matnni o‘qiyapmiz"],
  structure: ["Анализируем структуру сообщения", "Xabar tuzilishini tahlil qilyapmiz"],
  links: ["Проверяем ссылки", "Havolalarni tekshiryapmiz"],
  rules: ["Ищем признаки обмана", "Firibgarlik belgilarini qidiryapmiz"],
  cloud: ["Дополнительная проверка OpenAI", "OpenAI bilan tekshiryapmiz"],
  advice: ["Формируем рекомендации", "Tavsiyalar tayyorlayapmiz"],
};
export const errors: Record<string, Pair> = {
  "401": ["Откройте приложение заново из Telegram.", "Ilovani Telegram orqali qayta oching."],
  "429": ["Много проверок. Повторите через минуту.", "Bir daqiqadan keyin qayta urinib ko‘ring."],
  "413": ["До 6 МБ и 8000 знаков.", "6 MB va 8000 belgigacha."],
  image: [
    "Нужен чёткий JPG, PNG или WebP с текстом до 12 Мп.",
    "Matnli aniq JPG, PNG yoki WebP kerak, 12 MP gacha.",
  ],
  ocr: ["Не удалось прочитать текст. Вставьте его вручную.", "Matnni o‘qib bo‘lmadi. Qo‘lda kiriting."],
  empty: ["Введите сообщение или ссылку.", "Xabar yoki havola kiriting."],
  links: ["Можно проверить до 20 ссылок за раз.", "Bir vaqtda 20 tagacha havola."],
  network: ["Нет ответа от сервера. Повторите попытку.", "Server javob bermadi. Qayta urinib ko‘ring."],
};
