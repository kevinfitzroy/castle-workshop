import { copyFile, mkdir, readdir, rm } from "node:fs/promises";
import { extname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const output = join(root, "dist");
const assets = new Set([".png", ".stl", ".3mf"]);

async function copyAssets(relative) {
  await mkdir(join(output, relative), { recursive: true });
  for (const file of await readdir(join(root, relative), { withFileTypes: true })) {
    const path = join(relative, file.name);
    if (file.name.startsWith(".")) continue;
    if (file.isDirectory()) await copyAssets(path);
    else if (file.isFile() && (assets.has(extname(path)) || file.name === "catalog.json")) {
      await copyFile(join(root, path), join(output, path));
    }
  }
}

await rm(output, { recursive: true, force: true });
await mkdir(output);
for (const file of ["index.html", "style.css", "workshop.js", "kit-data.js", "gatehouse-print.zip", "THIRD_PARTY.txt"]) {
  await copyFile(join(root, file), join(output, file));
}
for (const folder of ["snap-kit", "joint-trials", "previews", "wedge-kit", "kit"]) await copyAssets(folder);
