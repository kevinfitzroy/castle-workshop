import { baseName, boardLimits, catalogForBoard, outsideCells, validBoard } from "../board.mjs";
import { courtyardFile } from "../print.mjs";
import { copy } from "../rules.mjs";
import { $, download } from "./dom.mjs";

export function downloadBoard(kit, board) {
  download(baseName(board) + ".3mf", courtyardFile(kit, board), "model/3mf");
}

export function bindBoardDialog(kit, getDesign, commit) {
  const { catalog } = kit;
  const cols = $("board-cols"), rows = $("board-rows");
  const values = () => ({ cols: Number(cols.value), rows: Number(rows.value) });
  const [maxCols, maxRows] = boardLimits(catalog.layout);
  for (const [input, limit] of [[cols, maxCols], [rows, maxRows]]) {
    for (let i = 1; i <= limit; i++) input.append(new Option(i + " 格", i));
    input.onchange = preview;
  }

  function preview() {
    const board = values(), next = catalogForBoard(catalog, board);
    const [w, h] = next.parts[0].size, [bx, by] = catalog.layout.bed;
    const outline = $("board-footprint");
    outline.style.width = 100 * w / bx + "%";
    outline.style.height = 100 * h / by + "%";
    outline.style.backgroundSize = 100 / board.cols + "% " + 100 / board.rows + "%";
    $("board-measure").textContent = w + " × " + h + " mm · 左右各留 " + (bx-w)/2 + " mm，上下各留 " + (by-h)/2 + " mm";
    const outside = outsideCells(next, getDesign().cells);
    $("board-impact").textContent = outside.length ? "将移出 " + outside.join("、") + " 的搭建内容。应用后可撤销。" : "格位从 A1 起保留，整块底板居中打印。";
    $("board-apply").textContent = outside.length ? "缩小并移出 " + outside.length + " 格" : "应用尺寸";
  }

  function open() {
    const { board } = getDesign();
    cols.value = board.cols;
    rows.value = board.rows;
    preview();
    $("board-dialog").showModal();
  }
  $("board-edit").onclick = open;
  $("board-download").onclick = () => downloadBoard(kit, getDesign().board);
  $("board-apply").onclick = () => {
    const board = values(), design = getDesign();
    if (validBoard(catalog.layout, board) && (board.cols !== design.board.cols || board.rows !== design.board.rows)) {
      const cells = copy(design.cells);
      for (const id of outsideCells(catalogForBoard(catalog, board), cells)) delete cells[id];
      commit({ ...design, board, cells }, true);
    }
    $("board-dialog").close();
  };
  return open;
}
