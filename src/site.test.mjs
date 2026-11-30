import assert from "node:assert/strict";
import { readFileSync, readdirSync, statSync } from "node:fs";
import test from "node:test";
import { FORMAT } from "./print.mjs";
import { readSession, restoreDesign, storageKey } from "./session.mjs";

const file = path => new URL(path, import.meta.url);
const text = path => readFileSync(file(path), "utf8");
const kit = {
  catalog: JSON.parse(text("../snap-kit/catalog.json")),
  examples: JSON.parse(text("../examples.json")),
};

test("the published page contains the controls of each view and resolves assets under a project subpath", () => {
  const html = text("../dist/index.html");
  assert.doesNotMatch(html, /<!-- include/);
  const ids = Array.from(html.matchAll(/\sid="([^"]+)"/g), m => m[1]);
  assert.equal(new Set(ids).size, ids.length);
  for (const [, id] of html.matchAll(/\s(?:aria-labelledby|for)="([^"]+)"/g)) assert.ok(ids.includes(id), id);
  const modules = ["app.mjs", ...readdirSync(file("./ui/")).filter(f => f.endsWith(".mjs")).map(f => "ui/" + f)];
  for (const path of modules) {
    for (const [, id] of text(path).matchAll(/\$\("([^"]+)"\)/g)) assert.ok(ids.includes(id), path + " needs #" + id);
  }
  for (const [, asset] of html.matchAll(/\s(?:href|src)="([^"]+)"/g)) {
    const location = new URL(asset, "https://example.org/castle-workshop/");
    assert.equal(location.origin, "https://example.org");
    assert.ok(location.pathname.startsWith("/castle-workshop/"), asset);
    assert.ok(statSync(file("../dist/" + asset)).isFile(), asset);
  }
  for (const part of kit.catalog.parts) {
    assert.ok(statSync(file("../dist/snap-kit/" + part.stl)).size > 0);
    if (part.group !== "accessory") assert.ok(statSync(file("../dist/previews/" + part.id + ".png")).size > 0);
  }
});

test("design and size-specific inventory survive the UI split and old saves still open", () => {
  const design = kit.examples.guardWatch;
  const doc = { format: FORMAT, revision: kit.catalog.revision, example: "guardWatch", board: design.board, cells: design.cells };
  const saved = new Map([[storageKey(doc.revision), JSON.stringify({ ...doc, stock: { "guard-sword": 2, "B01-3x1.3mf": 1 } })]]);
  const storage = { getItem: key => saved.get(key) ?? null };
  assert.deepEqual(readSession(kit, storage), { design: { example: doc.example, board: doc.board, cells: doc.cells }, stock: { "guard-sword": 2, "B01-3x1.3mf": 1 } });
  const [revision] = kit.catalog.legacyDesignRevisions;
  saved.set(storageKey(doc.revision), "{");
  saved.set(storageKey(revision), JSON.stringify({ format: FORMAT, revision, example: "wedgeCell", cells: kit.examples.snapCell.cells, stock: {wall: 5} }));
  const legacy = readSession(kit, storage);
  assert.equal(legacy.design.example, "snapCell");
  assert.deepEqual(legacy.design.board, kit.catalog.layout.defaultBoard);
  assert.deepEqual(legacy.stock, {});
  assert.equal(restoreDesign(kit, { ...doc, cells: { A1: [{ "S-top": "guard-sword" }] } }), null);
});
