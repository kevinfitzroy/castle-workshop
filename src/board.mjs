// Cell identifiers are anchored to the southwest corner across resizes.
export function boardLimits(layout) {
  return layout.bed.map(length => Math.floor(length / layout.pitch));
}

export function validBoard(layout, board) {
  const [cols, rows] = boardLimits(layout);
  return !!board && Number.isInteger(board.cols) && Number.isInteger(board.rows)
    && board.cols >= 1 && board.rows >= 1 && board.cols <= cols && board.rows <= rows;
}

export const baseName = board => "B01-" + board.cols + "x" + board.rows;
export const stockKey = part => part.id === "base" ? part.stl : part.id;

export function catalogForBoard(source, board) {
  if (!validBoard(source.layout, board)) throw new RangeError("底板尺寸超出打印面");
  const { cols, rows } = board, { pitch } = source.layout;
  const cells = [];
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      cells.push({ id: String.fromCharCode(65 + i) + (j + 1),
        x: (i - (cols - 1) / 2) * pitch, y: (j - (rows - 1) / 2) * pitch });
    }
  }
  const layout = { ...source.layout, board: { cols, rows }, cells };
  const parts = source.parts.map(p => p.id === "base" ? { ...p,
    stl: baseName(board) + ".3mf", name: "庭院底板 " + cols + " × " + rows,
    size: [cols*pitch, rows*pitch, p.size[2]], volumeCm3: Number((p.volumeCm3*cols*rows).toFixed(3)) } : p);
  return { ...source, layout, parts };
}

export function outsideCells(catalog, cells) {
  const inside = new Set(catalog.layout.cells.map(c => c.id));
  return Object.keys(cells).filter(id => !inside.has(id));
}
