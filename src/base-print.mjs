// Stitch the CAD tile at its straight edges. Interior side triangles disappear
// and the remaining boundary vertices share indices in the one exported solid.
import { strToU8, zipSync } from "three/addons/libs/fflate.module.js";
import { baseName, validBoard } from "./board.mjs";

const tiles = new WeakMap();
function indexTile(bytes, half) {
  if (tiles.has(bytes)) return tiles.get(bytes);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const count = view.getUint32(80, true);
  const vertices = [], triangles = [], indices = new Map();
  for (let i = 0; i < count; i++) {
    const ids = [];
    for (let j = 0; j < 3; j++) {
      const offset = 84 + i*50 + 12 + j*12;
      const p = [0, 4, 8].map(d => Math.round(view.getFloat32(offset+d, true)*100000)/100000);
      const key = p.join(",");
      if (!indices.has(key)) { indices.set(key, vertices.length); vertices.push(p); }
      ids.push(indices.get(key));
    }
    let side = "";
    for (const [axis, value, name] of [[0,-half,"W"],[0,half,"E"],[1,-half,"S"],[1,half,"N"]]) {
      if (ids.every(id => vertices[id][axis] === value)) { side = name; break; }
    }
    triangles.push({ ids, side });
  }
  const result = { vertices, triangles };
  tiles.set(bytes, result);
  return result;
}

export function baseMesh(bytes, layout, board) {
  if (!validBoard(layout, board)) throw new RangeError("底板超出打印面");
  const half = layout.pitch / 2, tile = indexTile(bytes, half);
  const vertices = [], faces = [], seams = new Map();
  for (let j = 0; j < board.rows; j++) {
    for (let i = 0; i < board.cols; i++) {
      const ox = (2*i + 1 - board.cols)*half, oy = (2*j + 1 - board.rows)*half;
      const boundary = { W:i===0, E:i===board.cols-1, S:j===0, N:j===board.rows-1 };
      const indices = tile.vertices.map(([x,y,z]) => {
        const p = [x+ox, y+oy, z];
        if (Math.abs(x) === half || Math.abs(y) === half) {
          const k = p.join(",");
          if (seams.has(k)) return seams.get(k);
          seams.set(k, vertices.length);
        }
        vertices.push(p);
        return vertices.length - 1;
      });
      for (const { ids, side } of tile.triangles) {
        if (!side || boundary[side]) faces.push([indices[ids[0]], indices[ids[1]], indices[ids[2]]]);
      }
    }
  }
  return { vertices, faces };
}

export function base3mf(bytes, layout, board) {
  const { vertices, faces } = baseMesh(bytes, layout, board);
  const name = baseName(board);
  const xml = '<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
    + '<resources><object id="1" type="model" name="'+name+'"><mesh><vertices>'
    + vertices.map(([x,y,z]) => '<vertex x="'+Number(x.toFixed(5))+'" y="'+Number(y.toFixed(5))+'" z="'+z+'"/>').join("")
    + '</vertices><triangles>' + faces.map(([a,b,c]) => '<triangle v1="'+a+'" v2="'+b+'" v3="'+c+'"/>').join("")
    + '</triangles></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 '
    + layout.bed[0]/2 + ' ' + layout.bed[1]/2 + ' 0"/></build></model>';
  return zipSync({
    "[Content_Types].xml": strToU8('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'),
    "_rels/.rels": strToU8('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'),
    "3D/3dmodel.model": strToU8(xml)
  }, { level: 4, mtime: new Date(2020, 0, 1) });
}
