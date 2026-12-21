const { createWorker } = require("tesseract.js");
const fs = require("node:fs");
const path = require("node:path");
async function read() {
  const langs = ["rus", "uzb", "uzb_cyrl", "eng"];
  const langPath = path.join(__dirname, "node_modules", "ocr-data");
  fs.mkdirSync(langPath, { recursive: true });
  for (const code of langs) {
    const name = code + ".traineddata.gz";
    const dest = path.join(langPath, name);
    if (!fs.existsSync(dest)) {
      const source = path.join(
        __dirname,
        "node_modules",
        "@tesseract.js-data",
        code,
        "4.0.0_best_int",
        name,
      );
      try {
        fs.linkSync(source, dest);
      } catch (e) {
        if (e.code !== "EEXIST") fs.copyFileSync(source, dest);
      }
    }
  }
  const w = await createWorker(langs, 1, { cacheMethod: "none", langPath });
  try {
    const { data } = await w.recognize(fs.readFileSync(0));
    if (data.confidence >= 25) process.stdout.write(data.text);
  } finally {
    await w.terminate();
  }
}
read().catch(() => process.exit(1));
