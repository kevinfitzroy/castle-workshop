import { readFile, writeFile } from "node:fs/promises";

const views = new URL("../src/views/", import.meta.url);
const template = await readFile(new URL("index.html", views), "utf8");
const include = /^([ \t]*)<!-- include ([a-z/-]+) -->$/gm;
let html = template;
for (const [marker, indent, name] of template.matchAll(include)) {
  const partial = await readFile(new URL(name + ".html", views), "utf8");
  const lines = partial.trimEnd().split("\n").map(line => line ? indent + line : "");
  html = html.replace(marker, () => lines.join("\n"));
}
if (html.includes("<!-- include")) throw new Error("Unresolved HTML include in src/views/index.html");
await writeFile(new URL("../index.html", import.meta.url), html);
