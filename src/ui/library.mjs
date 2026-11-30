import { $ } from "./dom.mjs";

export function buildLibrary(buildParts, selectPart, clearPreview) {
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
    button.onclick = () => selectPart(part.id);
    button.ondragstart = e => {
      selectPart(part.id);
      e.dataTransfer.setData("text/plain", part.id);
      e.dataTransfer.effectAllowed = "copy";
    };
    button.ondragend = clearPreview;
    $("parts").append(button);
  }
  $("type-count").textContent = buildParts.length + " 种";
}
