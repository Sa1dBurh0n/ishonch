const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const local = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";
const result = spawnSync(
  fs.existsSync("../" + local) ? local : "python",
  ["tests/browser.py", ...process.argv.slice(2)],
  { cwd: "..", stdio: "inherit" },
);
process.exit(result.status ?? 1);
