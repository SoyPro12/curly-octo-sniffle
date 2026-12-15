// PreToolUse: blokkeert tekstbewerkingen op binaire Unreal-assets en gegenereerde mappen,
// en houdt de twee builders elk aan hun kant van de grens tussen C++ en Blueprints.
import { readFileSync } from "node:fs";
import { relative, isAbsolute } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8") || "{}");
const file = String(input.tool_input?.file_path ?? input.tool_input?.notebook_path ?? "").replace(/\\/g, "/");
if (!file) process.exit(0);

const block = (message) => {
  console.error(message);
  process.exit(2);
};

const binaryExt = /\.(uasset|umap|ubulk|uexp|upk|pak)$/i;
const generatedDir = /(^|\/)(Binaries|Intermediate|Saved|DerivedDataCache)\//;

if (binaryExt.test(file) || generatedDir.test(file)) {
  block(
    `Geblokkeerd: ${file} is een binaire Unreal-asset of een gegenereerde map. ` +
      "Pas dit aan in de Unreal Editor (eventueel via de unreal-mcp-server), niet als tekst."
  );
}

// Pad binnen het project, zodat een map Source/ of Content/ van de engine niet meetelt.
const root = process.env.CLAUDE_PROJECT_DIR || input.cwd || process.cwd();
const inProject = isAbsolute(file) ? relative(root, file).replace(/\\/g, "/") : file.replace(/^\.\//, "");

// agent_type is de naam van de subagent die de tool aanroept; leeg in de hoofdsessie.
const agent = String(input.agent_type ?? "");

if (agent === "ue-blueprint-builder" && /^Source\//i.test(inProject)) {
  block(
    `Geblokkeerd: ${inProject} is C++. ue-blueprint-builder schrijft niet in Source/. ` +
      "Zet in je rapport welke functie, property of delegate er ontbreekt; ue-cpp-builder voegt die toe."
  );
}

if (agent === "ue-cpp-builder" && /^Content\//i.test(inProject)) {
  block(
    `Geblokkeerd: ${inProject} staat in Content/. ue-cpp-builder raakt geen assets aan. ` +
      "Zet in je rapport wat ue-blueprint-builder in de editor moet doen."
  );
}

process.exit(0);
