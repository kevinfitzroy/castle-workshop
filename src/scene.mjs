import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { STLLoader } from "three/addons/loaders/STLLoader.js";
import { attachments, keyOf, transform } from "./rules.mjs";
import { unpackFile } from "./print.mjs";

function rectangleLines(halfX, halfY, z, color, dashed = false) {
  const corners = [[-halfX,-halfY], [halfX,-halfY], [halfX,halfY], [-halfX,halfY], [-halfX,-halfY]];
  const geo = new THREE.BufferGeometry().setFromPoints(corners.map(([x,y]) => new THREE.Vector3(x,y,z)));
  const mat = dashed ? new THREE.LineDashedMaterial({ color, dashSize:3, gapSize:2 }) : new THREE.LineBasicMaterial({ color });
  const line = new THREE.Line(geo, mat);
  line.computeLineDistances();
  return line;
}

export class CastleView {
  constructor(host, overlay, kit, onPick, onSite, siteLabel) {
    this.host = host;
    this.overlay = overlay;
    this.layout = kit.catalog.layout;
    this.onSite = onSite;
    this.siteLabel = siteLabel;
    this.sites = [];
    this.shapes = new Map();
    this.meshes = new Map();
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    host.append(this.renderer.domElement);
    this.scene = new THREE.Scene();
    this.camera = new THREE.OrthographicCamera(-100, 100, 100, -100, 1, 1600);
    this.camera.up.set(0, 0, 1);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enablePan = false;
    this.controls.minPolarAngle = 0.12;
    this.controls.maxPolarAngle = 1.38;
    this.controls.minZoom = 0.55;
    this.controls.maxZoom = 3;
    this.controls.rotateSpeed = 0.65;
    this.controls.zoomSpeed = 0.85;
    this.scene.add(new THREE.HemisphereLight(0xfffaf0, 0xe7e1d6, 1.55));
    const fill = new THREE.DirectionalLight(0xf1f6fc, 1.15);
    fill.position.set(140, -45, 95);
    this.scene.add(fill);
    const sun = new THREE.DirectionalLight(0xfff4e3, 2.4);
    sun.position.set(-115, -150, 240);
    sun.castShadow = true;
    Object.assign(sun.shadow.camera, { left: -152, right: 152, top: 164, bottom: -155, near: 1, far: 650 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.normalBias = 0.13;
    sun.shadow.bias = -0.00015;
    sun.shadow.radius = 3;
    this.scene.add(sun);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(1800, 1800), new THREE.ShadowMaterial({ color: 0x304a3e, opacity: 0.17 }));
    ground.position.z = -0.35;
    ground.receiveShadow = true;
    this.scene.add(ground);
    const [bw,bh] = this.layout.bed, pitch = this.layout.pitch;
    const bed = new THREE.Mesh(new THREE.PlaneGeometry(bw,bh),
      new THREE.MeshStandardMaterial({ color:0xbacbbd, roughness:1 }));
    bed.position.z = -.26;
    bed.receiveShadow = true;
    this.scene.add(bed, rectangleLines(bw/2,bh/2,-.16,0x3c5c53),
      rectangleLines(Math.floor(bw/pitch)*pitch/2,Math.floor(bh/pitch)*pitch/2,-.13,0x617c70,true));
    const loader = new STLLoader();
    for (const part of kit.catalog.parts) {
      const geometry = loader.parse(unpackFile(kit, part.stl).buffer);
      geometry.computeBoundingBox();
      const material = new THREE.MeshStandardMaterial({ color: part.color, roughness: 0.82, metalness: 0 });
      this.shapes.set(part.id, { geometry, material });
    }
    this.ghostMaterial = new THREE.MeshBasicMaterial({
      color: 0x419478, transparent: true, opacity: 0.46, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1
    });
    this.ghost = new THREE.Mesh(new THREE.BufferGeometry(), this.ghostMaterial);
    this.ghost.visible = false;
    this.ghost.renderOrder = 1;
    this.scene.add(this.ghost);
    this.height = 150;
    this.controls.addEventListener("change", () => this.draw());
    new ResizeObserver(() => this.resize()).observe(host);
    this.resize();
    const ray = new THREE.Raycaster();
    let down = null;
    const canvas = this.renderer.domElement;
    canvas.addEventListener("pointerdown", e => { down = [e.clientX, e.clientY]; });
    canvas.addEventListener("pointercancel", () => { down = null; });
    canvas.addEventListener("pointerup", e => {
      if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 5) { down = null; return; }
      down = null;
      const site = this.nearest(e.clientX, e.clientY);
      if (site) { this.onSite(site.p); return; }
      const rect = canvas.getBoundingClientRect();
      const pointer = new THREE.Vector2(2 * (e.clientX - rect.left) / rect.width - 1, 1 - 2 * (e.clientY - rect.top) / rect.height);
      ray.setFromCamera(pointer, this.camera);
      const hit = ray.intersectObjects([...this.meshes.values()], false)[0];
      if (hit) onPick(hit.object.userData.location);
    });
    canvas.addEventListener("pointermove", e => {
      if (!e.buttons && this.sites.length) this.preview(this.nearest(e.clientX, e.clientY)?.p ?? null);
    });
    canvas.addEventListener("pointerleave", () => this.preview(null));
  }

  setLayout(layout) {
    if (this.layout === layout) return;
    this.layout = layout;
    if (this.grid) {
      this.scene.remove(this.grid);
      this.grid.geometry.dispose();
      this.grid.material.dispose();
    }
    const { cols, rows } = layout.board, w = cols*layout.pitch/2, h = rows*layout.pitch/2;
    const points = [], z = layout.baseTop+.025;
    for (let i=0; i<=cols; i++) points.push(-w+i*layout.pitch,-h,z,-w+i*layout.pitch,h,z);
    for (let j=0; j<=rows; j++) points.push(-w,-h+j*layout.pitch,z,w,-h+j*layout.pitch,z);
    const geo = new THREE.BufferGeometry().setAttribute("position",new THREE.Float32BufferAttribute(points,3));
    this.grid = new THREE.LineSegments(geo,new THREE.LineBasicMaterial({color:0x4e7364,transparent:true,opacity:.55}));
    this.scene.add(this.grid);
    const key = keyOf({cell:"",level:0,slot:"base"}), old = this.meshes.get(key);
    if (old) { this.scene.remove(old); old.dispose(); this.meshes.delete(key); }
    const shape = this.shapes.get("base");
    const base = new THREE.InstancedMesh(shape.geometry,shape.material,layout.cells.length);
    layout.cells.forEach(({x,y},i) => base.setMatrixAt(i,new THREE.Matrix4().makeTranslation(x,y,0)));
    base.computeBoundingBox();
    base.castShadow = base.receiveShadow = true;
    base.userData.location = {cell:"",level:0,slot:"base",part:"base"};
    this.meshes.set(key,base);
    this.scene.add(base);
  }

  resize() {
    const w = this.host.clientWidth, h = this.host.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    const aspect = w / h;
    const height = Math.max(this.height, (this.width ?? 0) / aspect);
    Object.assign(this.camera, { left: -height * aspect / 2, right: height * aspect / 2, top: height / 2, bottom: -height / 2 });
    this.camera.updateProjectionMatrix();
    this.draw();
  }

  position(mesh, p, attachment) {
    const t = transform(this.layout, p);
    mesh.matrixAutoUpdate = false;
    mesh.matrix.makeRotationZ(THREE.MathUtils.degToRad(t.rz)).setPosition(t.x, t.y, t.z);
    if (attachment) mesh.matrix.multiply(new THREE.Matrix4().fromArray(attachment));
    mesh.updateMatrixWorld(true);
  }

  setPieces(pieces) {
    const keep = new Set();
    for (const p of pieces) {
      const parent = keyOf(p);
      if (p.part === "base") { keep.add(parent); continue; }
      const objects = [{ part: p.part }, ...attachments(this.layout, p)];
      for (const [i, item] of objects.entries()) {
        const key = i ? parent + "/" + i : parent;
        keep.add(key);
        const shape = this.shapes.get(item.part);
        let mesh = this.meshes.get(key);
        if (!mesh) {
          mesh = new THREE.Mesh();
          mesh.castShadow = mesh.receiveShadow = true;
          this.scene.add(mesh);
          this.meshes.set(key, mesh);
        }
        mesh.geometry = shape.geometry;
        mesh.material = shape.material;
        mesh.userData.location = p;
        this.position(mesh, p, item.matrix);
      }
    }
    for (const [key, mesh] of this.meshes) {
      if (keep.has(key)) continue;
      this.scene.remove(mesh);
      this.meshes.delete(key);
    }
    this.draw();
  }

  home(keepDirection = false, fullBed = true) {
    if (!this.meshes.size) return;
    const backwards = keepDirection ? this.camera.position.clone().sub(this.controls.target).normalize()
      : new THREE.Vector3(0.71, -1.55, 0.87).normalize();
    const right = new THREE.Vector3().crossVectors(this.camera.up, backwards).normalize();
    const up = new THREE.Vector3().crossVectors(backwards, right).normalize();
    const bounds = new THREE.Box3(), point = new THREE.Vector3();
    const project = p => bounds.expandByPoint(new THREE.Vector3(p.dot(right),p.dot(up),p.dot(backwards)));
    if (fullBed) {
      for (const x of [-1,1]) for (const y of [-1,1]) project(point.set(x*this.layout.bed[0]/2,y*this.layout.bed[1]/2,0));
    }
    for (const mesh of this.meshes.values()) {
      const b = mesh.isInstancedMesh ? mesh.boundingBox : mesh.geometry.boundingBox;
      for (const x of [b.min.x,b.max.x]) for (const y of [b.min.y,b.max.y])
        for (const z of [b.min.z,b.max.z]) project(point.set(x,y,z).applyMatrix4(mesh.matrixWorld));
    }
    const extent = bounds.getSize(new THREE.Vector3()), center = bounds.getCenter(new THREE.Vector3());
    this.width = extent.x * 1.19;
    this.height = extent.y * 1.22;
    const target = right.multiplyScalar(center.x).addScaledVector(up, center.y).addScaledVector(backwards, center.z);
    this.controls.target.copy(target);
    this.camera.position.copy(target).addScaledVector(backwards, 365);
    this.camera.zoom = 1;
    this.controls.update();
    this.resize();
  }

  zoom(factor) {
    this.camera.zoom = THREE.MathUtils.clamp(this.camera.zoom * factor, this.controls.minZoom, this.controls.maxZoom);
    this.camera.updateProjectionMatrix();
    this.draw();
  }

  frameIfClipped(p) {
    const mesh = this.meshes.get(keyOf(p));
    if (!mesh) return;
    const top = mesh.geometry.boundingBox.getCenter(new THREE.Vector3());
    top.z = mesh.geometry.boundingBox.max.z;
    top.applyMatrix4(mesh.matrixWorld).project(this.camera);
    if (Math.abs(top.y) > 0.9 || Math.abs(top.x) > 0.93) this.home(true);
  }

  setSites(candidates, part) {
    this.overlay.replaceChildren();
    this.overlay.classList.toggle("dense", candidates.length > 40);
    this.part = part;
    this.preview(null);
    this.sites = candidates.map(p => {
      const t = transform(this.layout, p);
      const button = document.createElement("button");
      button.className = "snap";
      button.textContent = "+";
      button.title = button.ariaLabel = this.siteLabel(p);
      button.onclick = () => this.onSite(p);
      button.onpointerenter = button.onfocus = () => this.preview(p);
      button.onpointerleave = button.onblur = () => this.preview(null);
      this.overlay.append(button);
      return { p, button, point: new THREE.Vector3(t.x, t.y, t.z + 3.4), x: 0, y: 0 };
    });
    this.draw();
  }

  nearest(clientX, clientY) {
    const rect = this.host.getBoundingClientRect();
    const x = clientX - rect.left, y = clientY - rect.top;
    let within = this.sites.length > 40 ? 16 : 29, nearest = null;
    for (const site of this.sites) {
      const distance = Math.hypot(site.x - x, site.y - y);
      if (distance < within) { within = distance; nearest = site; }
    }
    return nearest;
  }

  preview(p) {
    const key = p ? keyOf(p) : "";
    if (key === this.ghostKey) return;
    this.ghostKey = key;
    this.ghost.visible = Boolean(p && this.part);
    if (this.ghost.visible) {
      this.ghost.geometry = this.shapes.get(this.part).geometry;
      this.position(this.ghost, p);
    }
    this.draw();
  }

  draw() {
    this.renderer.render(this.scene, this.camera);
    for (const site of this.sites) {
      const ndc = site.point.clone().project(this.camera);
      site.x = (ndc.x + 1) * this.host.clientWidth / 2;
      site.y = (1 - ndc.y) * this.host.clientHeight / 2;
      site.button.style.transform = "translate(" + site.x + "px," + site.y + "px)";
    }
  }
}
