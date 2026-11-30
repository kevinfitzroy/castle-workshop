import { catalogForBoard, validBoard } from "./board.mjs";
import { FORMAT } from "./print.mjs";
import { validDesign } from "./rules.mjs";

export const storageKey = revision => "print-stack.castle." + revision;
export const quantity = n => Number.isFinite(n) ? Math.max(0, Math.min(999, Math.trunc(n))) : 0;

export function restoreDesign(kit, doc) {
  if (doc?.format !== FORMAT) return null;
  const { catalog, examples } = kit;
  const legacy = catalog.legacyDesignRevisions.includes(doc.revision);
  if (!legacy && doc.revision !== catalog.revision) return null;
  const example = legacy && doc.example === "wedgeCell" ? "snapCell" : doc.example;
  const board = legacy ? catalog.layout.defaultBoard : doc.board;
  if (!Object.hasOwn(examples, example) || !validBoard(catalog.layout, board)) return null;
  if (!validDesign(catalogForBoard(catalog, board), doc.cells)) return null;
  return { example, board: { cols: board.cols, rows: board.rows }, cells: doc.cells };
}

export function readSession(kit, storage) {
  const { catalog } = kit;
  for (const revision of [catalog.revision, ...catalog.legacyDesignRevisions]) {
    let saved;
    try {
      saved = JSON.parse(storage.getItem(storageKey(revision)));
    } catch {
      continue;
    }
    const design = restoreDesign(kit, saved);
    if (!design) continue;
    const stock = {};
    if (saved.revision === catalog.revision) {
      for (const [key, count] of Object.entries(saved.stock ?? {})) {
        if (catalog.parts.some(p => p.id === key) || /^B01-[1-6]x[1-6]\.3mf$/.test(key)) {
          stock[key] = quantity(Number(count));
        }
      }
    }
    return { design, stock };
  }
  return null;
}
