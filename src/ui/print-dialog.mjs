import { stockKey } from "../board.mjs";
import { designName, printPackage, unpackFile } from "../print.mjs";
import { bill, csv } from "../rules.mjs";
import { quantity } from "../session.mjs";
import { downloadBoard } from "./board-dialog.mjs";
import { $, download } from "./dom.mjs";

function summary(rows) {
  const total = rows.reduce((n, row) => n + row.need, 0);
  const missing = rows.reduce((n, row) => n + row.missing, 0);
  $("bom-summary").textContent = "共需 " + rows.filter(r => r.need).length + " 种、" + total + " 件，" +
    (missing ? "按当前库存还需补打 " + missing + " 件。" : "当前库存已备齐。");
}

export function bindPrintDialog(kit, getDesign, getCatalog, stock, persist) {
  const rows = () => bill(getCatalog(), getDesign().cells, stock);
  const title = () => designName(kit, getDesign());
  $("csv-download").onclick = () => download(title() + "-BOM.csv", csv(getCatalog(), rows()), "text/csv;charset=utf-8");
  $("pack-download").onclick = () => download(title() + "-打印包.zip", printPackage(kit, getDesign(), stock), "application/zip");
  $("bom-open").onclick = () => {
    $("bom-project").textContent = title();
    const current = rows();
    summary(current);
    const body = $("bom-rows");
    body.replaceChildren();
    for (const { part, need, have, missing } of current) {
      const tr = body.insertRow(), name = tr.insertCell();
      const dot = document.createElement("span");
      dot.className = "dot";
      dot.style.backgroundColor = part.color;
      const code = document.createElement("small");
      code.textContent = part.code;
      name.append(dot, document.createTextNode(part.name), code);
      tr.insertCell().textContent = need;
      const input = document.createElement("input");
      input.type = "number";
      input.inputMode = "numeric";
      input.min = 0;
      input.max = 999;
      input.value = have;
      input.ariaLabel = part.name + "已有数量";
      tr.insertCell().append(input);
      const deficit = tr.insertCell();
      deficit.className = "shortage";
      deficit.textContent = missing;
      input.oninput = () => {
        const key = stockKey(part);
        stock[key] = quantity(input.valueAsNumber);
        deficit.textContent = Math.max(0, need - stock[key]);
        summary(rows());
        persist();
      };
      input.onchange = () => { input.value = stock[stockKey(part)] ?? 0; };
      const file = document.createElement("button");
      file.textContent = part.id === "base" ? "3MF" : "STL";
      file.ariaLabel = "下载" + part.name + " " + file.textContent;
      file.onclick = part.id === "base" ? () => downloadBoard(kit, getDesign().board)
        : () => download(part.stl, unpackFile(kit, part.stl), "application/octet-stream");
      tr.insertCell().append(file);
    }
    $("bom-dialog").showModal();
  };
}
