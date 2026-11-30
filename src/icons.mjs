// Small, single-stroke toolbar icons. Draw at device resolution, including offline.
const paths = {
  book: "M3 5 Q8 3 12 6 Q16 3 21 5 V19 Q16 17 12 20 Q8 17 3 19 Z M12 6 V20",
  list: "M8 6 H20 M8 12 H20 M8 18 H20 M3 6 H4 M3 12 H4 M3 18 H4",
  device: "M3 5 H21 V16 H3 Z M9 20 H15 M12 16 V20",
  chevron: "M6 9 L12 15 L18 9",
  brick: "M3 10 H21 V20 H3 Z M6 10 V6 H10 V10 M14 10 V6 H18 V10",
  erase: "M3 14 L13 4 Q14 3 15 4 L21 10 L11 20 H8 Z M8 9 L16 16 M10 20 H21",
  undo: "M8 4 L3 9 L8 14 M4 9 H14 C22 9 22 19 14 19 H11",
  redo: "M16 4 L21 9 L16 14 M20 9 H10 C2 9 2 19 10 19 H13",
  minus: "M5 12 H19", plus: "M5 12 H19 M12 5 V19",
  frame: "M3 9 V4 H8 M16 4 H21 V9 M21 15 V20 H16 M8 20 H3 V15 M9 12 L12 9 L15 12 L12 15 Z",
  orbit: "M3 13 C3 6 15 3 19 7 C23 11 15 19 8 19 C4 19 2 17 3 13 Z M13 11 A1.6 1.6 0 1 0 13 14 A1.6 1.6 0 1 0 13 11",
  cube: "M12 2 L21 7 V17 L12 22 L3 17 V7 Z M3 7 L12 12 L21 7 M12 12 V22",
  target: "M12 3 A9 9 0 1 0 12 21 A9 9 0 1 0 12 3 M12 1 V6 M12 18 V23 M1 12 H6 M18 12 H23 M11 12 H13",
  fit: "M2 13 H5 V10 H8 V13 H11 V20 H2 Z M14 5 H22 V10 H19 V13 H16 V10 H14 Z",
  download: "M12 3 V15 M7 10 L12 15 L17 10 M4 15 V20 H20 V15",
  close: "M6 6 L18 18 M18 6 L6 18",
  folder: "M2 6 H9 L12 9 H22 L20 19 H3 Z"
};

export function drawIcons() {
  for (const el of document.querySelectorAll("i[data-icon]")) {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 72;
    const ctx = canvas.getContext("2d");
    ctx.scale(3, 3);
    ctx.strokeStyle = getComputedStyle(el).color;
    ctx.lineWidth = 1.7;
    ctx.lineCap = ctx.lineJoin = "round";
    ctx.stroke(new Path2D(paths[el.dataset.icon]));
    el.setAttribute("aria-hidden", "true");
    el.replaceChildren(canvas);
  }
}
