import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { deflateSync } from "node:zlib";
import { courtyardFile, printPackage } from "./src/print.mjs";
import { baseName, catalogForBoard } from "./src/board.mjs";
import { validDesign } from "./src/rules.mjs";

const root = dirname(fileURLToPath(import.meta.url));
const partDir = join(root, "snap-kit");
const catalog = JSON.parse(await readFile(join(partDir, "catalog.json"), "utf8"));
const examples = JSON.parse(await readFile(join(root, "examples.json"), "utf8"));
for (const [name, design] of Object.entries(examples)) {
  if (!validDesign(catalogForBoard(catalog, design.board), design.cells)) throw new Error("Invalid example " + name);
}
const files = {};
for (const part of catalog.parts) {
  const source = await readFile(join(partDir, part.stl));
  files[part.stl] = deflateSync(source, { level: 9 }).toString("base64");
}
const kit = { catalog, examples, files };
await writeFile(join(root, "kit-data.js"), "window.CASTLE_KIT=" + JSON.stringify(kit) + ";\n");
const sample = examples.gatehouse;
await writeFile(join(partDir, baseName(sample.board) + ".3mf"), courtyardFile(kit, sample.board));
await writeFile(join(root, "gatehouse-print.zip"), printPackage(kit, { ...sample, example: "gatehouse" }, {}));
