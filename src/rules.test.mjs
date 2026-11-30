import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { unzipSync, strFromU8 } from "three/addons/libs/fflate.module.js";
import { attachments, bill, copy, insert, remove, sites, transform, validDesign } from "./rules.mjs";
import { catalogForBoard, outsideCells, stockKey, validBoard } from "./board.mjs";
import { baseMesh } from "./base-print.mjs";
import { printPackage } from "./print.mjs";

const read = path => readFileSync(new URL(path, import.meta.url));
const source = JSON.parse(read("../snap-kit/catalog.json"));
const catalog = catalogForBoard(source, source.layout.defaultBoard);
const examples = JSON.parse(read("../examples.json"));
const pos = (slot, level = 0) => ({ cell: "A1", level, slot });

test("an edge accepts one wall and a cap needs all four walls", () => {
  const cells = {};
  assert.equal(sites(catalog, cells, "wall").length, 24);
  assert.equal(insert(catalog, cells, "roof", pos("cap")), false);
  for (const { id } of catalog.layout.edges) assert.ok(insert(catalog, cells, "window", pos(id)));
  assert.equal(insert(catalog, cells, "gate", pos("N")), false);
  assert.equal(insert(catalog, cells, "floor", pos("cap")), true);
  assert.equal(remove(cells, pos("S")), false);
  assert.ok(insert(catalog, cells, "gate", pos("E", 1)));
  assert.equal(remove(cells, pos("cap")), false);
  assert.ok(remove(cells, pos("E", 1)));
  assert.ok(remove(cells, pos("cap")));
  assert.ok(remove(cells, pos("S")));
  assert.ok(validDesign(catalog, cells));
});

test("roofs terminate a stack, floors extend it only up to three storeys", () => {
  const cells = {};
  for (let level = 0; level < 3; level++) {
    for (const { id } of catalog.layout.edges) assert.ok(insert(catalog, cells, "wall", pos(id, level)));
    assert.ok(insert(catalog, cells, "floor", pos("cap", level)));
  }
  assert.equal(insert(catalog, cells, "wall", pos("N", 3)), false);
  assert.ok(remove(cells, pos("cap", 2)));
  assert.ok(insert(catalog, cells, "roof", pos("cap", 2)));
  assert.equal(sites(catalog, cells, "wall").some(p => p.cell === "A1"), false);
});

test("foreign, floating or conflicting saved designs fail validation", () => {
  for (const { board, cells } of Object.values(examples)) assert.ok(validDesign(catalogForBoard(source,board), cells));
  for (const bad of [null, [], { B4: [{ N: "wall" }] }, { A1: [{ cap: "roof" }] },
    { A1: [{ S: "floor" }] }, { A1: [{ S: "gate" }, { E: "window" }] }, { A1: [{}] }]) {
    assert.equal(validDesign(catalog, bad), false);
  }
  const altered = copy(examples.gatehouse.cells);
  altered.A2[1].unknown = "wall";
  assert.equal(validDesign(catalog, altered), false);
});

test("90° turns and the upper bearing height follow CAD parameters", () => {
  const layout = catalog.layout, a1 = layout.cells.find(c => c.id === "A1");
  const east = layout.edges.find(e => e.id === "E");
  const upper = layout.baseTop + layout.wallRise + layout.floorRise;
  assert.deepEqual(transform(layout, pos("E", 1)), { x: a1.x + east.x, y: a1.y + east.y, z: upper - layout.seatDepth, rz: 90 });
  assert.deepEqual(transform(layout, pos("cap", 1)), { x: a1.x, y: a1.y, z: upper + layout.wallRise, rz: 0 });
});

test("default manufacturing package matches the real STL bytes and exact bill", () => {
  const rows = bill(catalog, examples.gatehouse.cells, { wall: 12, window: 2 });
  assert.deepEqual(rows.map(r => r.need), [1, 9, 7, 2, 0, 1, 2, 0, 0, 0, 0]);
  assert.deepEqual(rows.map(r => r.missing), [1, 0, 5, 2, 0, 1, 2, 0, 0, 0, 0]);
  const zip = unzipSync(read("../gatehouse-print.zip"));
  assert.deepEqual(JSON.parse(strFromU8(zip["design.json"])).cells, examples.gatehouse.cells);
  for (const { part, need } of rows) {
    if (part.id === "base") {
      const model = "3D/3dmodel.model";
      assert.deepEqual(unzipSync(zip[part.stl])[model],unzipSync(read("../snap-kit/"+part.stl))[model]);
    }
    else if (need) assert.deepEqual(Buffer.from(zip["STL/" + part.stl]), read("../snap-kit/" + part.stl));
    else assert.equal(zip["STL/" + part.stl], undefined);
  }
  assert.match(strFromU8(zip["BOM.csv"]), /"9","0","9","wall.stl"/);
  assert.match(strFromU8(zip["打印与搭建.txt"]), /第 2 层/);
});

test("a closing frame adds only its externally installed snap face", () => {
  const cells = copy(examples.snapCell.cells);
  const needs = () => Object.fromEntries(bill(catalog, cells, {}).map(r => [r.part.id, r.need]));
  assert.equal(needs().face, 1);
  cells.A1[0].cap = "floor";
  assert.ok(insert(catalog, cells, "frame", { cell:"A1", level:1, slot:"W" }));
  assert.equal(needs().face, 2);
  assert.equal(sites(catalog, cells, "wedge").length, 0);
  assert.equal(attachments(catalog.layout, {level:1,slot:"N",part:"wall"}).length, 0);
});

test("guards share exposed edge studs with walls and occupy wall tops independently", () => {
  const cells = {};
  assert.ok(insert(catalog, cells, "guard-rider", pos("S")));
  assert.equal(insert(catalog, cells, "wall", pos("S")), false);
  assert.equal(insert(catalog, cells, "guard-sword", pos("S-top")), false);
  for (const side of ["W", "N", "E"]) assert.ok(insert(catalog, cells, "window", pos(side)));
  assert.equal(insert(catalog, cells, "roof", pos("cap")), false);
  assert.ok(remove(cells, pos("S")));
  assert.ok(insert(catalog, cells, "gate", pos("S")));
  assert.ok(insert(catalog, cells, "guard-shield", pos("S-top")));
  assert.ok(validDesign(catalog, {A1: [{"S-top": "guard-shield", ...cells.A1[0]}]}));
  assert.equal(validDesign(catalog, {A1: [{"N-top": "guard-shield"}]}), false);
  assert.equal(insert(catalog, cells, "guard-rider", pos("S-top")), false);
  assert.equal(remove(cells, pos("S")), false);
  assert.equal(insert(catalog, cells, "floor", pos("cap")), false);
  const base = transform(catalog.layout, pos("S"));
  assert.deepEqual(transform(catalog.layout, pos("S-top")), {...base, z: base.z + catalog.layout.wallRise});
  assert.ok(remove(cells, pos("S-top")));
  assert.ok(insert(catalog, cells, "roof", pos("cap")));
  assert.equal(sites(catalog, cells, "guard-shield").some(p => p.cell === "A1"), false);
});

test("a guard can occupy the final exposed deck and must come off before that deck", () => {
  const cells = {};
  for (let level = 0; level < 3; level++) {
    for (const {id} of catalog.layout.edges) assert.ok(insert(catalog, cells, "wall", pos(id,level)));
    assert.ok(insert(catalog, cells, "floor", pos("cap",level)));
  }
  assert.ok(insert(catalog, cells, "guard-sword", pos("W",3)));
  assert.ok(validDesign(catalog, cells));
  assert.equal(insert(catalog, cells, "wall", pos("N",3)), false);
  assert.equal(remove(cells, pos("cap",2)), false);
  assert.ok(remove(cells, pos("W",3)));
  assert.ok(remove(cells, pos("cap",2)));
});

test("the guard example exports all three actual STLs and distinguishes wall-top placements", () => {
  const kit = JSON.parse(read("../kit-data.js").toString().slice("window.CASTLE_KIT=".length, -2));
  const design = {...examples.guardWatch, example:"guardWatch"};
  const rows = bill(catalogForBoard(source, design.board), design.cells, {"guard-shield":1});
  const zip = unzipSync(printPackage(kit, design, {"guard-shield":1}));
  assert.deepEqual(JSON.parse(strFromU8(zip["design.json"])).cells, design.cells);
  for (const r of rows.filter(r => r.part.group === "figure")) {
    assert.equal(r.need, 1);
    assert.deepEqual(Buffer.from(zip["STL/" + r.part.stl]), read("../snap-kit/" + r.part.stl));
    assert.equal(r.missing, r.part.id === "guard-shield" ? 0 : 1);
  }
  assert.match(strFromU8(zip["打印与搭建.txt"]), /南面墙头 G01 持剑守卫/);
  assert.match(strFromU8(zip["打印与搭建.txt"]), /南面 G03 骑马守卫/);
});

test("rectangular board bounds, occupied cells and size-specific inventory", () => {
  for (let cols=1; cols<=6; cols++) for (let rows=1; rows<=6; rows++) {
    const c=catalogForBoard(source,{cols,rows}), cells=c.layout.cells;
    assert.equal(cells.length,cols*rows);
    assert.equal(cells[0].x,-(cols-1)*20 || 0);
    assert.equal(cells.at(-1).y,(rows-1)*20);
    assert.equal(sites(c,{},"wall").length,4*cols*rows);
    assert.deepEqual(c.parts[0].size.slice(0,2),[cols*40,rows*40]);
    const stock={ [stockKey(c.parts[0])]:1 };
    assert.equal(bill(c,{},stock)[0].missing,0);
    if (cols!==3 || rows!==2) assert.equal(bill(catalog,{},stock)[0].missing,1);
  }
  for (const b of [null,{cols:7,rows:1},{cols:2,rows:0},{cols:1.5,rows:2}]) assert.equal(validBoard(source.layout,b),false);
  assert.deepEqual(outsideCells(catalogForBoard(source,{cols:2,rows:1}),{A1:[{}],C2:[{}]}),["C2"]);
});

test("adjacent CAD tiles export as one closed manifold without internal sides", () => {
  const mesh=baseMesh(read("../snap-kit/base-cell.stl"),source.layout,{cols:2,rows:2});
  const edges=new Map();
  for (const f of mesh.faces) {
    assert.ok(!f.every(i=>mesh.vertices[i][0]===0) && !f.every(i=>mesh.vertices[i][1]===0));
    for (let j=0;j<3;j++) {
      const a=f[j],b=f[(j+1)%3], key=Math.min(a,b)+"/"+Math.max(a,b);
      const uses=edges.get(key) ?? [0,0]; uses[0]++; uses[1]+=a<b?1:-1; edges.set(key,uses);
    }
  }
  assert.ok([...edges.values()].every(([uses,winding])=>uses===2 && winding===0));
  assert.equal(mesh.vertices.length-edges.size+mesh.faces.length,2);
});
