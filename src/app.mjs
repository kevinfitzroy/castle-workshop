import { bill, copy, csv, insert, keyOf, partAt, placed, removalIssue, remove, sites, slotLabel, validDesign } from "./rules.mjs";
import { FORMAT, courtyardFile, designName, printPackage, unpackFile } from "./print.mjs";
import { baseName, boardLimits, catalogForBoard, outsideCells, stockKey, validBoard } from "./board.mjs";
import { CastleView } from "./scene.mjs";
import { drawIcons } from "./icons.mjs";

const kit = window.CASTLE_KIT;
const $ = id => document.getElementById(id);
const source = kit.catalog;
let catalog = catalogForBoard(source, source.layout.defaultBoard);
let parts = new Map(catalog.parts.map(part => [part.id, part]));
const buildParts = source.parts.filter(part => part.group !== "accessory");
const storeKey = "print-stack.castle." + catalog.revision;
const levels = ["一层", "二层", "三层", "顶层平台"];
const label = p => p.slot === "base" ? "底板" : p.cell + " · " + levels[p.level] + " · " + slotLabel(p.slot);
const qty = n => Number.isFinite(n) ? Math.max(0, Math.min(999, Math.trunc(n))) : 0;
const preset = example => ({ example, board: copy(kit.examples[example].board), cells: copy(kit.examples[example].cells) });
const stock = {};
let design = preset("gatehouse"), selected = null, mode = "build", view = null;
let undoStack = [], redoStack = [], noticeTimer;

function restore(doc) {
  if (doc?.format !== FORMAT) return null;
  const legacy = source.legacyDesignRevisions.includes(doc.revision);
  if (!legacy && doc.revision !== source.revision) return null;
  const example = legacy && doc.example === "wedgeCell" ? "snapCell" : doc.example;
  const board = legacy ? source.layout.defaultBoard : doc.board;
  if (!Object.hasOwn(kit.examples, example) || !validBoard(source.layout, board)
    || !validDesign(catalogForBoard(source, board), doc.cells)) return null;
  return { example, board: {cols:board.cols, rows:board.rows}, cells: doc.cells };
}

try {
  for (const revision of [source.revision, ...source.legacyDesignRevisions]) {
    const saved = JSON.parse(localStorage.getItem("print-stack.castle."+revision));
    const loaded = restore(saved);
    if (!loaded) continue;
    design = loaded;
    if (saved.revision === source.revision) for (const [key,n] of Object.entries(saved.stock ?? {})) {
      if (parts.has(key) || /^B01-[1-6]x[1-6]\.3mf$/.test(key)) stock[key] = qty(Number(n));
    }
    break;
  }
} catch { /* A fresh session works when browser storage is unavailable. */ }

function persist() {
  const status = $("save-state").querySelector("span");
  try {
    localStorage.setItem(storeKey, JSON.stringify({ format: FORMAT, revision: catalog.revision, ...design, stock }));
    status.textContent = "已保存在此设备";
  } catch {
    status.textContent = "当前会话 · 可导出保存";
  }
}

function notify(message) {
  $("notice").textContent = message;
  $("notice").hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { $("notice").hidden = true; }, 3200);
}

function commit(next, resetView = false) {
  undoStack.push(design);
  if (undoStack.length > 60) undoStack.shift();
  redoStack = [];
  design = next;
  persist();
  refresh(resetView);
}

function travel(from, to) {
  if (!from.length) return;
  const previous = design;
  to.push(previous);
  design = from.pop();
  persist();
  refresh(previous.example !== design.example);
}

function installAt(p) {
  if (!selected || mode !== "build") return;
  const cells = copy(design.cells);
  if (!insert(catalog, cells, selected, p)) { notify("这个接口当前无法安装所选零件。"); return; }
  commit({ ...design, cells });
  view?.frameIfClipped(p);
  notify("已放置" + parts.get(selected).name + " · " + label(p));
}

function takeOff(p) {
  const issue = removalIssue(design.cells, p);
  if (issue) { notify(issue); return; }
  const cells = copy(design.cells);
  const name = parts.get(partAt(cells, p)).name;
  if (remove(cells, p)) {
    commit({ ...design, cells });
    notify("已拆下" + name + " · " + label(p));
  }
}

function selection(part) {
  mode = "build"; selected = part;
  refreshTools();
  if (part === "base") openBoard();
}

function setMode(next) {
  mode = next;
  selected = null;
  refreshTools();
}

function choosePiece(p) {
  if (mode === "erase") takeOff(p);
  else if (!selected || selected === "base") notify(parts.get(p.part).name + " · " + label(p));
}

function emptyReason(partId) {
  switch (parts.get(partId)?.group) {
    case "cap": return "装齐同一格的四面墙，取下墙头上的守卫，就能盖楼板或塔顶。";
    case "figure": return "底板、楼板或墙头需要一个空卡点。可以先移走一名守卫。";
    default: return "当前可用墙位已占满。拆下一个零件，或装楼板开始上一层。";
  }
}

function refreshTools() {
  const candidates = selected && mode === "build" ? sites(catalog, design.cells, selected) : [];
  $("build-mode").setAttribute("aria-pressed", mode === "build");
  $("erase-mode").setAttribute("aria-pressed", mode === "erase");
  for (const button of $("parts").children) button.setAttribute("aria-pressed", selected === button.dataset.part);
  view?.setSites(candidates, selected);
  const piece = parts.get(selected);
  if (mode === "erase") $("part-detail").textContent = "点模型拆下零件。先拆最高处，才能拆承重墙。";
  else if (piece?.group === "base") $("part-detail").textContent = piece.name + " · " + piece.size.slice(0, 2).join(" × ") + " mm · 一件成形";
  else if (piece?.group === "figure" && candidates.length) $("part-detail").textContent = "把" + piece.name + "扣在底板、楼板或墙头的空卡点上。";
  else if (piece) $("part-detail").textContent = piece.name + " · " + (candidates.length ? candidates.length + " 处可安装，悬停可预览。" : emptyReason(selected));
  else $("part-detail").textContent = "卡片上的数量是作品已使用的件数。";
  if ($("position-dialog").open) fillLocations();
}

function planFallback(pieces) {
  const plan = $("plan");
  plan.hidden = false;
  plan.replaceChildren();
  const grid = document.createElement("div");
  grid.className = "plan-cells";
  const { cols, rows } = design.board, { pitch, bed } = catalog.layout;
  grid.style.gridTemplateColumns = "repeat("+cols+",1fr)";
  grid.style.gridTemplateRows = "repeat("+rows+",1fr)";
  grid.style.width = 100*cols*pitch/bed[0]+"%";
  grid.style.height = 100*rows*pitch/bed[1]+"%";
  plan.append(grid);
  const cells = [...catalog.layout.cells].sort((a, b) => b.y - a.y || a.x - b.x);
  for (const cell of cells) {
    const block = document.createElement("div");
    const title = document.createElement("b"); title.textContent = cell.id;
    const local = pieces.filter(p => p.cell === cell.id);
    const top = local.at(-1);
    const detail = top ? levels[top.level] + " · " + local.length + " 件" : "空格";
    block.title = cell.id+" · "+detail;
    block.append(title);
    if (top) block.append(document.createTextNode(levels[top.level]));
    grid.append(block);
  }
}

function refresh(resetView = false) {
  const {cols,rows} = design.board, pitch = source.layout.pitch;
  if (catalog.layout.board.cols !== cols || catalog.layout.board.rows !== rows) {
    catalog = catalogForBoard(source, design.board);
    parts = new Map(catalog.parts.map(p => [p.id,p]));
    resetView = true;
  }
  $("board-size").textContent = cols+" × "+rows+" 格 · "+cols*pitch+" × "+rows*pitch+" mm";
  view?.setLayout(catalog.layout);
  const pieces = placed(catalog, design.cells);
  const storeys = Math.max(0, ...pieces.filter(p => parts.get(p.part).group === "wall").map(p => p.level + 1));
  $("design-select").querySelector('[value="empty"]').textContent = design.example === "empty" ? designName(kit, design) : kit.examples.empty.name;
  const reset = $("design-select").querySelector('[value="reset"]');
  const original = kit.examples[design.example];
  reset.hidden = cols===original.board.cols && rows===original.board.rows && JSON.stringify(design.cells)===JSON.stringify(original.cells);
  $("design-select").value = design.example;
  const billRows = bill(catalog, design.cells, stock);
  const total = billRows.reduce((n, row) => n + row.need, 0);
  $("scene-count").textContent = total + " 件";
  $("scene-levels").textContent = storeys ? storeys + " 层建筑" : pieces.length > 1 ? "庭院" : "空白底板";
  $("total-count").textContent = String(total);
  $("undo").disabled = !undoStack.length;
  $("redo").disabled = !redoStack.length;
  for (const { part, need } of billRows.filter(row => row.part.group !== "accessory")) {
    $("parts").querySelector('[data-part="' + part.id + '"] .part-quantity').textContent = "×" + need;
  }
  if (view) {
    view.setPieces(pieces);
    if (resetView) view.home();
  } else planFallback(pieces);
  refreshTools();
}

function makeParts() {
  for (const part of buildParts) {
    const button = document.createElement("button");
    button.className = "part"; button.dataset.part = part.id;
    button.draggable = part.group !== "base";
    button.ariaLabel = part.name;
    const code = document.createElement("span"); code.className = "part-id"; code.textContent = part.code;
    const img = document.createElement("img"); img.alt = ""; img.src = "previews/" + part.id + ".png";
    const line = document.createElement("span"); line.className = "part-line";
    const count = document.createElement("span"); count.className = "part-quantity";
    line.append(document.createTextNode(part.name), count); button.append(code, img, line);
    button.onclick = () => selection(part.id);
    button.ondragstart = e => {
      selection(part.id);
      e.dataTransfer.setData("text/plain", part.id);
      e.dataTransfer.effectAllowed = "copy";
    };
    button.ondragend = () => view?.preview(null);
    $("parts").append(button);
  }
  $("type-count").textContent = buildParts.length + " 种";
}

function openPositions() {
  if (!selected || selected === "base") {
    if (mode === "build") selection("wall");
  }
  $("position-part").value = mode === "erase" ? "remove" : selected;
  fillLocations();
  $("position-dialog").showModal();
}

let listed = [];
function fillLocations() {
  const erasing = mode === "erase";
  listed = erasing ? placed(catalog, design.cells).filter(p => !removalIssue(design.cells, p))
    : sites(catalog, design.cells, selected);
  const select = $("position-site"), last = select.value;
  select.replaceChildren(...listed.map(p => new Option(label(p) + (erasing ? " · " + parts.get(p.part).name : ""), keyOf(p))));
  if (listed.some(p => keyOf(p) === last)) select.value = last;
  if (!listed.length) select.append(new Option("暂无可用位置", ""));
  select.disabled = $("position-apply").disabled = !listed.length;
  $("position-apply").textContent = erasing ? "拆下这件" : "放上去";
  $("position-note").textContent = listed.length ? "A 列在左、1 排在前，列向右数、排向后数。" :
    erasing ? "只剩底板，可以重新开始搭建。" : emptyReason(selected);
}

function download(file, data, type) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const link = document.createElement("a");
  link.href = url; link.download = file; document.body.append(link);
  link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 15000);
}

const boardValues = () => ({cols:Number($("board-cols").value),rows:Number($("board-rows").value)});
function updateBoardPreview() {
  const board=boardValues(), next=catalogForBoard(source,board), [w,h]=next.parts[0].size;
  const [bx,by]=source.layout.bed, outline=$("board-footprint");
  outline.style.width=100*w/bx+"%"; outline.style.height=100*h/by+"%";
  outline.style.backgroundSize=100/board.cols+"% "+100/board.rows+"%";
  $("board-measure").textContent=w+" × "+h+" mm · 左右各留 "+(bx-w)/2+" mm，上下各留 "+(by-h)/2+" mm";
  const outside=outsideCells(next,design.cells);
  $("board-impact").textContent=outside.length ? "将移出 "+outside.join("、")+" 的搭建内容。应用后可撤销。" : "格位从 A1 起保留，整块底板居中打印。";
  $("board-apply").textContent=outside.length ? "缩小并移出 "+outside.length+" 格" : "应用尺寸";
}
function openBoard() {
  $("board-cols").value=design.board.cols; $("board-rows").value=design.board.rows;
  updateBoardPreview();
  $("board-dialog").showModal();
}
const [maxCols,maxRows]=boardLimits(source.layout);
for (const [id,max] of [["board-cols",maxCols],["board-rows",maxRows]]) {
  for (let i=1;i<=max;i++) $(id).append(new Option(i+" 格",i));
  $(id).onchange=updateBoardPreview;
}
$("board-edit").onclick=openBoard;
$("board-apply").onclick=() => {
  const board=boardValues();
  if (validBoard(source.layout,board) && (board.cols!==design.board.cols || board.rows!==design.board.rows)) {
    const cells=copy(design.cells);
    for (const id of outsideCells(catalogForBoard(source,board),cells)) delete cells[id];
    commit({...design, board, cells},true);
  }
  $("board-dialog").close();
};
function downloadBase() {
  download(baseName(design.board)+".3mf",courtyardFile(kit,design.board),"model/3mf");
}
$("board-download").onclick=downloadBase;

function bomSummary(rows) {
  const total = rows.reduce((n, r) => n + r.need, 0);
  const missing = rows.reduce((n, r) => n + r.missing, 0);
  $("bom-summary").textContent = "共需 " + rows.filter(r => r.need).length + " 种、" + total + " 件，" + (missing ? "按当前库存还需补打 " + missing + " 件。" : "当前库存已备齐。");
}

function openBill() {
  $("bom-project").textContent = designName(kit, design);
  const rows = bill(catalog, design.cells, stock);
  bomSummary(rows);
  const body = $("bom-rows");
  body.replaceChildren();
  for (const { part, need, have, missing } of rows) {
    const tr = body.insertRow(), name = tr.insertCell();
    const dot = document.createElement("span"); dot.className = "dot"; dot.style.backgroundColor = part.color;
    const code = document.createElement("small"); code.textContent = part.code;
    name.append(dot, document.createTextNode(part.name), code);
    tr.insertCell().textContent = need;
    const input = document.createElement("input");
    input.type = "number"; input.inputMode = "numeric"; input.min = 0; input.max = 999; input.value = have;
    input.ariaLabel = part.name + "已有数量";
    tr.insertCell().append(input);
    const deficit = tr.insertCell(); deficit.className = "shortage"; deficit.textContent = missing;
    input.oninput = () => {
      const key = stockKey(part);
      stock[key] = qty(input.valueAsNumber);
      deficit.textContent = Math.max(0, need - stock[key]);
      bomSummary(bill(catalog, design.cells, stock));
      persist();
    };
    input.onchange = () => { input.value = stock[stockKey(part)] ?? 0; };
    const file = document.createElement("button"); file.textContent = part.id==="base" ? "3MF" : "STL";
    file.ariaLabel = "下载" + part.name + " " + file.textContent;
    file.onclick = part.id==="base" ? downloadBase : () => download(part.stl, unpackFile(kit, part.stl), "application/octet-stream");
    tr.insertCell().append(file);
  }
  $("bom-dialog").showModal();
}

drawIcons();
makeParts();
try {
  view = new CastleView($("world"), $("markers"), kit, choosePiece, installAt, p => "安装 · " + label(p));
} catch (error) {
  console.warn("3D 视图未能启动，启用点位拼装。", error);
  $("world").replaceChildren();
  $("view-hint").textContent = "平面视图 · 可按位置拼装";
  document.querySelector(".library .subtle").textContent = "选择零件，再用「按位置拼装」放上去。";
  document.querySelector(".camera-tools").hidden = true;
}
if (view && matchMedia("(pointer: coarse)").matches) $("view-hint").textContent = "单指旋转 · 双指缩放";
for (const part of buildParts.filter(p => p.group !== "base")) $("position-part").append(new Option("搭建 · " + part.name, part.id));
$("position-part").append(new Option("拆下零件", "remove"));
$("position-part").onchange = e => e.target.value === "remove" ? setMode("erase") : selection(e.target.value);
$("position-apply").onclick = () => {
  const site = listed.find(p => keyOf(p) === $("position-site").value);
  if (site) (mode === "erase" ? takeOff : installAt)(site);
};
$("position-open").onclick = openPositions;
$("build-mode").onclick = () => setMode("build");
$("erase-mode").onclick = () => setMode("erase");
$("design-select").append(new Option("重新搭建当前作品", "reset"));
$("design-select").onchange = e => {
  const next = e.target.value === "reset" ? design.example : e.target.value;
  setMode("build");
  commit(preset(next), true);
};
$("undo").onclick = () => travel(undoStack, redoStack);
$("redo").onclick = () => travel(redoStack, undoStack);
$("zoom-in").onclick = () => view?.zoom(1.2);
$("zoom-out").onclick = () => view?.zoom(1 / 1.2);
$("home-view").onclick = () => view?.home();
$("close-view").onclick = () => view?.home(true,false);
$("help-open").onclick = () => $("help-dialog").showModal();
$("bom-open").onclick = openBill;
$("csv-download").onclick = () => download(designName(kit, design) + "-BOM.csv", csv(catalog, bill(catalog, design.cells, stock)), "text/csv;charset=utf-8");
$("pack-download").onclick = () => download(designName(kit, design) + "-打印包.zip", printPackage(kit, design, stock), "application/zip");
$("fit-download").href = catalog.fitUrl;
for (const dialog of document.querySelectorAll("dialog")) {
  dialog.querySelector(".close").onclick = () => dialog.close();
  dialog.addEventListener("click", e => {
    if (e.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
  });
}

$("import-design").onchange = async e => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size > 65536) throw new Error("size");
    const doc = JSON.parse(await file.text());
    const loaded=restore(doc);
    if (!loaded) throw new Error("design");
    setMode("build");
    commit(loaded, true);
    $("import-note").textContent = "";
    $("help-dialog").close();
    notify("已恢复作品，可撤销。");
  } catch { $("import-note").textContent = "请选用相同套件版本打印包里的 design.json。"; }
  e.target.value = "";
};

const viewport = $("viewport");
viewport.addEventListener("dragover", e => {
  if (!view || !selected || selected === "base") return;
  e.preventDefault();
  const target = view.nearest(e.clientX, e.clientY);
  e.dataTransfer.dropEffect = target ? "copy" : "none";
  view.preview(target?.p ?? null);
});
viewport.addEventListener("drop", e => {
  e.preventDefault();
  if (!view || !selected || e.dataTransfer.getData("text/plain") !== selected) return;
  const target = view.nearest(e.clientX, e.clientY);
  if (target) installAt(target.p);
  else notify("把零件拖到亮起的接口上，再松手。");
  view.preview(null);
});
document.addEventListener("keydown", e => {
  if (document.querySelector("dialog[open]") || ["INPUT","SELECT","TEXTAREA"].includes(e.target.tagName)) return;
  if (e.key === "Escape") setMode("build");
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") {
    e.preventDefault();
    if (e.shiftKey) travel(redoStack, undoStack); else travel(undoStack, redoStack);
  }
});
persist();
refresh(true);
