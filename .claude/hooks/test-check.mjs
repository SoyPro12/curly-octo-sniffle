// PostToolUse: waarschuwt (blokkeert niet) als een .cpp in de gamemodule geen bijhorende test heeft.
// "Bijhorend" betekent: een bestand in Source/RobotRogueliteTests include't de header met dezelfde naam.
// Wie bewust geen eigen test schrijft, zet in de .cpp een regel "// Geen eigen test: <reden>".
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join, basename } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8") || "{}");
const file = String(input.tool_input?.file_path ?? "").replace(/\\/g, "/");
if (!/(^|\/)Source\/RobotRoguelite\/.+\.cpp$/i.test(file)) process.exit(0);

const name = basename(file, ".cpp");
if (name === "RobotRoguelite") process.exit(0); // modulebestand

if (existsSync(file) && /\/\/\s*Geen eigen test:/i.test(readFileSync(file, "utf8"))) process.exit(0);

const root = process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd();
const testsDir = join(root, "Source", "RobotRogueliteTests");
if (!existsSync(testsDir)) process.exit(0);

const includePattern = new RegExp(`#include\\s+"(?:[^"]*/)?${name}\\.h"`);
const walk = (dir) =>
  readdirSync(dir, { withFileTypes: true }).flatMap((entry) =>
    entry.isDirectory() ? walk(join(dir, entry.name)) : /\.(cpp|h)$/i.test(entry.name) ? [join(dir, entry.name)] : []
  );

const covered = walk(testsDir).some((testFile) => includePattern.test(readFileSync(testFile, "utf8")));
if (covered) process.exit(0);

process.stdout.write(
  JSON.stringify({
    hookSpecificOutput: {
      hookEventName: "PostToolUse",
      additionalContext:
        `${name}.cpp heeft geen test: geen enkel bestand in Source/RobotRogueliteTests include't ${name}.h. ` +
        "Schrijf een Automation Test voor de logica (bij voorkeur eerst), of zet in de .cpp een regel " +
        "\"// Geen eigen test: <reden>\" als testen hier geen zin heeft.",
    },
  })
);
process.exit(0);
