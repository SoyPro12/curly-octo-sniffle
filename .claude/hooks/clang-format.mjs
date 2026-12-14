// PostToolUse: formatteert C++-bestanden met clang-format als er een .clang-format in het project staat.
import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8") || "{}");
const file = String(input.tool_input?.file_path ?? "");
if (!/\.(cpp|h|hpp|inl)$/i.test(file)) process.exit(0);

const root = process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd();
if (!existsSync(join(root, ".clang-format")) || !existsSync(file)) process.exit(0);

const result = spawnSync("clang-format", ["-i", "--style=file", file], { stdio: "ignore", shell: false });
if (result.error) process.exit(0); // clang-format niet geïnstalleerd: niets doen
process.exit(0);
