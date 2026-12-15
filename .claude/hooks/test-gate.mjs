// Stop en SubagentStop (ue-cpp-builder): Claude en de C++-builder mogen pas afronden als gewijzigde C++ gebouwd en getest is.
// Draait zelf geen build (dat duurt minuten en botst met een open editor). Hij kijkt alleen
// of er niet-gecommitte wijzigingen in Source/ of het .uproject zijn die nieuwer zijn dan het
// laatste testrapport, of of dat rapport niet groen was. Zo ja, dan moet Claude verder.
import { readFileSync, statSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8") || "{}");
// Al één keer tegengehouden in deze beurt: niet blijven blokkeren.
if (input.stop_hook_active) process.exit(0);

const root = process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd();

const git = spawnSync("git", ["status", "--porcelain", "--untracked-files=all", "--", "Source", "RobotRoguelite.uproject"], {
  cwd: root,
  encoding: "utf8",
});
if (git.status !== 0) process.exit(0);

const changed = git.stdout
  .split("\n")
  .filter(Boolean)
  .map((line) => line.slice(3).trim().replace(/^"|"$/g, ""))
  .map((path) => (path.includes(" -> ") ? path.split(" -> ")[1] : path))
  .filter((path) => /\.(cpp|h|hpp|inl|cs|uproject)$/i.test(path));
if (changed.length === 0) process.exit(0);

let newestChange = 0;
for (const path of changed) {
  const full = join(root, path);
  if (existsSync(full)) newestChange = Math.max(newestChange, statSync(full).mtimeMs);
}

const block = (reason) => {
  process.stdout.write(JSON.stringify({ decision: "block", reason }));
  process.exit(0);
};

const howTo =
  "Draai `powershell -NoProfile -ExecutionPolicy Bypass -File Tools\\build-and-test.ps1` (of /ue-build-test) en toon de uitvoer. " +
  "Kan dat niet (editor heeft het project open, geen Unreal Engine op deze machine), zeg dat dan uitdrukkelijk in je antwoord in plaats van te melden dat het klaar is.";

const index = join(root, "Saved", "Automation", "Reports", "index.json");
if (!existsSync(index)) {
  block(`Er zijn C++-wijzigingen (${changed.length} bestand(en)) maar er is nog geen testrapport. ${howTo}`);
}

const reportTime = statSync(index).mtimeMs;
if (newestChange > reportTime) {
  block(`De C++ in ${changed.join(", ")} is gewijzigd na de laatste testrun. ${howTo}`);
}

try {
  const report = JSON.parse(readFileSync(index, "utf8").replace(/^﻿/, ""));
  if ((report.failed ?? 0) > 0 || (report.notRun ?? 0) > 0) {
    block(`De laatste testrun was niet groen (mislukt: ${report.failed ?? 0}, niet gedraaid: ${report.notRun ?? 0}). Los dat op of meld het. ${howTo}`);
  }
} catch {
  block(`Het testrapport ${index} is onleesbaar. ${howTo}`);
}

process.exit(0);
