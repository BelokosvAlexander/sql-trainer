import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const args = process.argv.slice(2);
let host = "127.0.0.1";
let port = "7100";

for (let index = 0; index < args.length; index += 1) {
  if (args[index] === "--host" && args[index + 1]) {
    host = args[index + 1];
    index += 1;
  } else if (args[index].startsWith("--host=")) {
    host = args[index].slice("--host=".length);
  } else if (args[index] === "--port" && args[index + 1]) {
    port = args[index + 1];
    index += 1;
  } else if (args[index].startsWith("--port=")) {
    port = args[index].slice("--port=".length);
  }
}

const localPython = process.platform === "win32"
  ? path.join(root, ".venv", "Scripts", "python.exe")
  : path.join(root, ".venv", "bin", "python");
const python = process.env.PYTHON || (existsSync(localPython) ? localPython : "python");
const child = spawn(python, ["run.py", "--host", host, "--port", port], {
  cwd: root,
  stdio: "inherit",
});

function stop(signal) {
  if (!child.killed) child.kill(signal);
}
process.on("SIGINT", () => stop("SIGINT"));
process.on("SIGTERM", () => stop("SIGTERM"));
child.on("error", (error) => {
  console.error(`Не удалось запустить Python: ${error.message}`);
  process.exitCode = 1;
});
child.on("exit", (code, signal) => {
  process.exitCode = code ?? (signal ? 1 : 0);
});
