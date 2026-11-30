import { strToU8, unzlibSync, zipSync } from "three/addons/libs/fflate.module.js";
import { MAX_STOREYS, assemblySlots, bill, csv, slotLabel } from "./rules.mjs";
import { catalogForBoard } from "./board.mjs";
import { base3mf } from "./base-print.mjs";

export const FORMAT = "print-stack.castle/1";

export function designName(kit, design) {
  return design.example === "empty" && Object.keys(design.cells).length ? "我的城堡" : kit.examples[design.example].name;
}

function assemblySteps(catalog, cells) {
  const parts = new Map(catalog.parts.map(p => [p.id, p]));
  const depth = Math.max(0, ...Object.values(cells).map(stack => stack.length));
  const lines = ["", "本作品的装配顺序", "先放 B01 庭院底板。"];
  for (let level = 0; level < depth; level++) {
    lines.push("", level === MAX_STOREYS ? "顶层平台" : "第 " + (level + 1) + " 层");
    for (const { id } of catalog.layout.cells) {
      const row = cells[id]?.[level];
      if (!row) continue;
      const installed = [];
      for (const slot of assemblySlots(catalog.layout)) {
        if (row[slot]) {
          const part = parts.get(row[slot]);
          installed.push(slotLabel(slot) + " " + part.code + " " + part.name);
        }
      }
      lines.push(id + "   " + installed.join(" / "));
    }
  }
  return lines;
}

const sourceFiles = new WeakMap();
export function unpackFile(kit, name) {
  if (!sourceFiles.has(kit)) sourceFiles.set(kit, new Map());
  const files = sourceFiles.get(kit);
  if (!files.has(name)) files.set(name, unzlibSync(Uint8Array.from(atob(kit.files[name]), c => c.charCodeAt(0))));
  return files.get(name);
}

const lastCourtyard = new WeakMap();
export function courtyardFile(kit, board) {
  const previous = lastCourtyard.get(kit);
  if (previous?.cols === board.cols && previous.rows === board.rows) return previous.bytes;
  const template = kit.catalog.parts.find(p => p.id === "base").stl;
  const bytes = base3mf(unpackFile(kit, template), kit.catalog.layout, board);
  lastCourtyard.set(kit, { cols:board.cols, rows:board.rows, bytes });
  return bytes;
}

export function printPackage(kit, design, stock) {
  const catalog = catalogForBoard(kit.catalog, design.board);
  const rows = bill(catalog, design.cells, stock);
  const saved = { format: FORMAT, revision: catalog.revision, example: design.example, board: design.board, cells: design.cells };
  const contents = {
    "BOM.csv": strToU8(csv(catalog, rows)),
    "design.json": strToU8(JSON.stringify(saved, null, 2)),
    "打印与搭建.txt": strToU8([
      designName(kit, design) + " · 方堡工坊",
      "套件版本 " + catalog.revision + "，单位为毫米。",
      "庭院底板为 " + design.board.cols + " × " + design.board.rows + " 格，实物 " + catalog.parts[0].size.slice(0,2).join(" × ") + " mm。打开 B01 的 3MF，整块居中打印一件。",
      "标准件在 STL 文件夹内。按 BOM.csv 的「需要」列准备总数，「补打」列已扣除库存。Bambu Studio 选择 P2S，PLA、0.4 mm 喷嘴、0.20 mm 层高，原方向、100%、无支撑。",
      "每面墙从上方按住中央卡点，压到墙脚贴平。四墙装齐后，把层板或塔顶带浅凹记号的一边朝北，轻压这一边扣住。拆盖时从记号边轻掀，再向上提。",
      "W04 收口墙框先装，W05 面板可在封顶后从正面按入，扣住右侧卡点。如果相邻格会遮住正面，先装面板再搭邻格。",
      ...(rows.some(r => r.need && r.part.group === "figure") ? ["守卫竖直打印，底座的孔朝向热床。安装时将底座长边沿墙对齐，按底座扣入。拆时捏住底座轻晃上提。写有「墙头」的位置先装墙，再装守卫。"] : []),
      "1 排在南，排号向北递增。A 列在西，列号向东递增。层板顶部可以继续扣入上一层的墙。",
      "在拼装台的「玩法 → 读入作品」选择 design.json，可以旋转查看本作品及每个零件的位置。",
      "接口采用实打确认的两道缺口档，单侧凸肩 0.20 mm。整座的累计公差和拔力以实际装配为准。",
      ...assemblySteps(catalog, design.cells)
    ].join("\r\n"))
  };
  for (const { part, need } of rows) {
    if (!need) continue;
    if (part.id === "base") contents[part.stl] = [courtyardFile(kit, design.board), { level:0 }];
    else contents["STL/" + part.stl] = unpackFile(kit, part.stl);
  }
  return zipSync(contents, { level: 6 });
}
