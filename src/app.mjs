import { bill, copy, insert, keyOf, partAt, placed, removalIssue, remove, sites, slotLabel } from "./rules.mjs";
import { FORMAT, designName } from "./print.mjs";
import { catalogForBoard } from "./board.mjs";
import { CastleView } from "./scene.mjs";
import { drawIcons } from "./icons.mjs";
import { readSession, restoreDesign, storageKey } from "./session.mjs";
import { bindBoardDialog } from "./ui/board-dialog.mjs";
import { bindPrintDialog } from "./ui/print-dialog.mjs";
import { buildLibrary } from "./ui/library.mjs";
import { $, bindDialogClosing } from "./ui/dom.mjs";

const kit = window.CASTLE_KIT;
const source = kit.catalog;
let catalog = catalogForBoard(source, source.layout.defaultBoard);
let parts = new Map(catalog.parts.map(part => [part.id, part]));
const buildParts = source.parts.filter(part => part.group !== "accessory");
const storeKey = storageKey(catalog.revision);
const levels = ["一层", "二层", "三层", "顶层平台"];
const label = p => p.slot === "base" ? "底板" : p.cell + " · " + levels[p.level] + " · " + slotLabel(p.slot);
const preset = example => ({ example, board: copy(kit.examples[example].board), cells: copy(kit.examples[example].cells) });
const stock = {};
let design = preset("gatehouse"), selected = null, mode = "build", view = null;
let undoStack = [], redoStack = [], noticeTimer;

try {
  const saved = readSession(kit, localStorage);
  if (saved) {
    design = saved.design;
    Object.assign(stock, saved.stock);
  }
} catch { /* The workshop also works when browser storage is unavailable. */ }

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

const getDesign = () => design;
const openBoard = bindBoardDialog(kit, getDesign, commit);
bindPrintDialog(kit, getDesign, () => catalog, stock, persist);
bindDialogClosing();
drawIcons();
buildLibrary(buildParts, selection, () => view?.preview(null));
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
for (const [key, example] of Object.entries(kit.examples)) {
  $("design-select").append(new Option(example.name, key));
}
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
$("fit-download").href = catalog.fitUrl;
$("import-design").onchange = async e => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size > 65536) throw new Error("size");
    const doc = JSON.parse(await file.text());
    const loaded = restoreDesign(kit, doc);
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
