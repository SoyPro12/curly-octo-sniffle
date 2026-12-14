// PreToolUse: blokkeert tekstbewerkingen op binaire Unreal-assets en gegenereerde mappen.
import { readFileSync } from "node:fs";

const input = JSON.parse(readFileSync(0, "utf8") || "{}");
const file = String(input.tool_input?.file_path ?? input.tool_input?.notebook_path ?? "").replace(/\\/g, "/");
if (!file) process.exit(0);

const binaryExt = /\.(uasset|umap|ubulk|uexp|upk|pak)$/i;
const generatedDir = /(^|\/)(Binaries|Intermediate|Saved|DerivedDataCache)\//;

if (binaryExt.test(file) || generatedDir.test(file)) {
  console.error(
    `Geblokkeerd: ${file} is een binaire Unreal-asset of een gegenereerde map. ` +
      "Pas dit aan in de Unreal Editor (eventueel via de unreal-mcp-server), niet als tekst."
  );
  process.exit(2);
}
process.exit(0);
