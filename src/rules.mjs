import { stockKey } from "./board.mjs";

// A location is a cell, storey, and named socket on the actual printed kit.
export const MAX_STOREYS = 3;
export const BASE = { cell: "", level: 0, slot: "base" };
export const keyOf = p => [p.cell, p.level, p.slot].join("/");
export const storeyAt = (cells, p) => cells[p.cell]?.[p.level] ?? {};
export const partAt = (cells, p) => p.slot === "base" ? "base" : storeyAt(cells, p)[p.slot];
export const copy = value => JSON.parse(JSON.stringify(value));
const wallTop = edge => edge + "-top";
export const slotLabel = slot => {
  const [edge, top] = slot.split("-");
  return { S: "南面", E: "东面", N: "北面", W: "西面", cap: "顶部" }[edge] + (top ? "墙头" : "");
};

export function assemblySlots(layout) {
  const edges = layout.edges.map(e => e.id);
  return [...edges, ...edges.map(wallTop), "cap"];
}

export function placed(catalog, cells) {
  const pieces = [{ ...BASE, part: "base" }];
  for (const cell of catalog.layout.cells) {
    for (const [level, storey] of (cells[cell.id] ?? []).entries()) {
      for (const slot of assemblySlots(catalog.layout)) {
        if (storey[slot]) pieces.push({ cell: cell.id, level, slot, part: storey[slot] });
      }
    }
  }
  return pieces;
}

export function transform(layout, p) {
  if (p.slot === "base") return { x: 0, y: 0, z: 0, rz: 0 };
  const cell = layout.cells.find(c => c.id === p.cell);
  const z = layout.baseTop + p.level * (layout.wallRise + layout.floorRise);
  if (p.slot === "cap") return { x: cell.x, y: cell.y, z: z + layout.wallRise, rz: 0 };
  const [side, top] = p.slot.split("-");
  const edge = layout.edges.find(e => e.id === side);
  const height = z - (layout.seatDepth ?? 0) + (top ? layout.wallRise : 0);
  return { x: cell.x + edge.x, y: cell.y + edge.y, z: height, rz: edge.rz };
}

// A front-closing frame carries its separate decorative face.
export function attachments(layout, p) {
  const a = layout.auxiliary;
  if (!a || p.slot === "base" || p.part?.startsWith("guard-")) return [];
  if (p.slot === "cap") return a.cap;
  return [...(p.level === 0 ? a.firstWall : []), ...(p.part === "frame" ? a.frame : [])];
}

export function sites(catalog, cells, part) {
  const group = catalog.parts.find(item => item.id === part)?.group;
  if (!["wall", "cap", "figure"].includes(group)) return [];
  const structural = new Set(catalog.parts.filter(item => item.group === "wall").map(item => item.id));
  const candidates = [];
  for (const { id: cell } of catalog.layout.cells) {
    const last = group === "figure" ? MAX_STOREYS : MAX_STOREYS - 1;
    for (let level = 0; level <= last; level++) {
      const storey = cells[cell]?.[level] ?? {};
      if (!storey.cap) {
        const edges = catalog.layout.edges;
        if (group === "cap") {
          if (edges.every(({id}) => structural.has(storey[id]) && !storey[wallTop(id)])) {
            candidates.push({ cell, level, slot: "cap" });
          }
        } else for (const { id } of edges) {
          if (!storey[id]) candidates.push({ cell, level, slot: id });
          else if (group === "figure" && structural.has(storey[id]) && !storey[wallTop(id)]) {
            candidates.push({ cell, level, slot: wallTop(id) });
          }
        }
      }
      if (storey.cap !== "floor") break;
    }
  }
  return candidates;
}

export function removalIssue(cells, p) {
  if (p.slot === "base") return "底板托住整座城堡，始终保留一块。";
  if (!partAt(cells, p)) return "这个位置已经空了。";
  if (storeyAt(cells, p)[wallTop(p.slot)]) return "先取下这面墙上的守卫，再拆墙。";
  if (p.slot !== "cap" && storeyAt(cells, p).cap) return "先拆下这格上方的楼板或塔顶，再拆墙。";
  if (p.slot === "cap" && Object.keys(cells[p.cell]?.[p.level + 1] ?? {}).length) {
    return "这块楼板还托着上一层，请先从顶层开始拆。";
  }
  return "";
}

export function insert(catalog, cells, part, p) {
  if (!sites(catalog, cells, part).some(site => keyOf(site) === keyOf(p))) return false;
  const storeys = cells[p.cell] ??= [];
  const storey = storeys[p.level] ??= {};
  storey[p.slot] = part;
  return true;
}

export function remove(cells, p) {
  if (removalIssue(cells, p)) return false;
  const storeys = cells[p.cell];
  delete storeys[p.level][p.slot];
  if (!Object.keys(storeys[p.level]).length) storeys.pop();
  if (!storeys.length) delete cells[p.cell];
  return true;
}

// Restore files and browser saves by replaying a bottom-up physical assembly.
export function validDesign(catalog, cells) {
  if (!cells || typeof cells !== "object" || Array.isArray(cells)) return false;
  const checked = {};
  for (const [cell, stack] of Object.entries(cells)) {
    if (!catalog.layout.cells.some(c => c.id === cell) || !Array.isArray(stack) || !stack.length || stack.length > MAX_STOREYS + 1) return false;
    for (const [level, storey] of stack.entries()) {
      if (!storey || typeof storey !== "object" || Array.isArray(storey) || !Object.keys(storey).length) return false;
      const keys = Object.keys(storey);
      const slots = assemblySlots(catalog.layout);
      if (!keys.every(k => slots.includes(k))) return false;
      for (const slot of slots.filter(k => Object.hasOwn(storey,k))) {
        if (!insert(catalog, checked, storey[slot], { cell, level, slot })) return false;
      }
    }
  }
  return true;
}

export function bill(catalog, cells, stock) {
  const counts = Object.fromEntries(catalog.parts.map(p => [p.id, 0]));
  for (const p of placed(catalog, cells)) {
    counts[p.part]++;
    for (const extra of attachments(catalog.layout, p)) counts[extra.part]++;
  }
  return catalog.parts.map(part => {
    const need = counts[part.id], have = stock[stockKey(part)] || 0;
    return { part, need, have, missing: Math.max(0, need - have) };
  });
}

export function csv(catalog, rows) {
  const quote = s => '"' + String(s).replaceAll('"', '""') + '"';
  const lines = [["零件编号", "版本", "名称", "材料", "颜色", "需要", "已有", "补打", "打印文件"]];
  for (const { part, need, have, missing } of rows) {
    lines.push([part.code, catalog.revision, part.name, "PLA", part.color, need, have, missing, part.stl]);
  }
  return "\uFEFF" + lines.map(row => row.map(quote).join(",")).join("\r\n") + "\r\n";
}
