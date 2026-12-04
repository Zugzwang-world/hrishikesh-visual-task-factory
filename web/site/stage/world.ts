// The stage's world: one three.js renderer, one scene, one camera, driven only on the engine
// clock. Built from the packs' own scene files (scene.json + scene.glb); nothing is modelled here
// and nothing is fetched from another site (meshopt's decoder is bundled; the lighting is local).
// Frames: scene files are Blender's world (Z up); three is Y up. See web/lib/geometry.ts.

import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { LineSegments2 } from "three/examples/jsm/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "three/examples/jsm/lines/LineSegmentsGeometry.js";
import { LineMaterial } from "three/examples/jsm/lines/LineMaterial.js";
import { blenderToThree, cameraPose, frustumCorners } from "@/lib/geometry";
import type { CameraData, Quat, SceneData, Vec3 } from "@/lib/types";
import { DUR, ease, now, onFrame, reducedMotion, tween } from "../engine/clock";
import type { ShotName } from "../engine/types";
import type { Camera, Mark, Measure, Role, SceneRef, StageAPI } from "./api";

// ---- colours: blue and orange carry meaning and are used for nothing else -------------------
const ROLE_HEX: Record<Role, string> = { truth: "#2a78d6", shortcut: "#eb6834", evidence: "#f2efe8" };
const ROLE_INK: Record<Role, string> = { truth: "#8ab8f0", shortcut: "#f5a27f", evidence: "#d6d2ca" };
const RIG = "#d6d2ca"; // camera outlines: warm white, never a meaning colour
const HALO = "#06080b";
const GROUND = 0x0b0d12;

// Blender world -> three world: a -90 degree turn about X.
const C = new THREE.Matrix4().makeRotationX(-Math.PI / 2);
const C_INV = new THREE.Matrix4().makeRotationX(Math.PI / 2);

type Pose = { position: Vec3; rotation: Quat };
type PoseFile = { objects: Record<string, Record<string, Pose>> };

function blenderMatrix(p: Pose): THREE.Matrix4 {
  const [w, x, y, z] = p.rotation ?? [1, 0, 0, 0];
  return new THREE.Matrix4().compose(
    new THREE.Vector3(...p.position),
    new THREE.Quaternion(x, y, z, w),
    new THREE.Vector3(1, 1, 1),
  );
}

function lerpPose(a: Pose, b: Pose, kp: number, kr: number): Pose {
  const qa = new THREE.Quaternion(a.rotation[1], a.rotation[2], a.rotation[3], a.rotation[0]);
  const qb = new THREE.Quaternion(b.rotation[1], b.rotation[2], b.rotation[3], b.rotation[0]);
  const q = qa.slerp(qb, kr);
  return {
    position: [0, 1, 2].map((i) => a.position[i] + (b.position[i] - a.position[i]) * kp) as Vec3,
    rotation: [q.w, q.x, q.y, q.z],
  };
}

// ---- a scene, loaded once and cached ----------------------------------------------------------

type ObjNode = {
  node: THREE.Object3D;
  ref: THREE.Matrix4; // node matrix as loaded
  refPose: Pose | null; // the scene file's pose the 3D file was built at
  after: THREE.Matrix4 | null; // M_b(refPose)^-1 · C^-1 · ref
  localBox: THREE.Box3; // bounds in the node's own frame
  name: string;
};

type Rig = {
  cam: CameraData;
  group: THREE.Group;
  line: LineSegments2;
  pose: NonNullable<ReturnType<typeof cameraPose>>;
  label: HTMLSpanElement;
};

type Loaded = {
  key: string;
  ref: SceneRef;
  data: SceneData;
  root: THREE.Group; // everything for this scene
  objects: Map<string, ObjNode>;
  gripper: THREE.Object3D[]; // the gripper's parts, moved together
  gripperRef: THREE.Matrix4[];
  gripperRig: THREE.Group | null; // the gripper camera's outline rides with the gripper
  tip: THREE.Vector3; // three world, as loaded
  tableY: number;
  rigs: Map<string, Rig>;
  base: string; // url folder
};

// ---- camera states ----------------------------------------------------------------------------

/** shift: how far right (fraction of the viewport's width) the subject sits, so words can sit on
 * calm space at the left. Eye shots keep 0: the picture must line up pixel for pixel. */
type CamState = { pos: THREE.Vector3; target: THREE.Vector3; quat: THREE.Quaternion; fov: number; shift: number };

const UP = new THREE.Vector3(0, 1, 0);
const _m = new THREE.Matrix4();

function lookQuat(pos: THREE.Vector3, target: THREE.Vector3): THREE.Quaternion {
  _m.lookAt(pos, target, UP);
  return new THREE.Quaternion().setFromRotationMatrix(_m);
}

function sph(pos: THREE.Vector3, pivot: THREE.Vector3) {
  const d = pos.clone().sub(pivot);
  const r = d.length();
  return { r, az: Math.atan2(d.x, d.z), el: Math.asin(THREE.MathUtils.clamp(d.y / Math.max(r, 1e-6), -1, 1)) };
}

function fromSph(pivot: THREE.Vector3, r: number, az: number, el: number): THREE.Vector3 {
  return new THREE.Vector3(
    pivot.x + r * Math.cos(el) * Math.sin(az),
    pivot.y + r * Math.sin(el),
    pivot.z + r * Math.cos(el) * Math.cos(az),
  );
}

function angDelta(a: number, b: number): number {
  let d = b - a;
  while (d > Math.PI) d -= 2 * Math.PI;
  while (d < -Math.PI) d += 2 * Math.PI;
  return d;
}

// ---- lines ------------------------------------------------------------------------------------

function fatLines(points: THREE.Vector3[], color: string, width: number, opacity: number, order: number) {
  const geo = new LineSegmentsGeometry();
  geo.setPositions(points.flatMap((p) => [p.x, p.y, p.z]));
  const mat = new LineMaterial({
    color: new THREE.Color(color).getHex(),
    linewidth: width,
    transparent: true,
    opacity,
    depthTest: false,
    depthWrite: false,
  });
  const line = new LineSegments2(geo, mat);
  line.renderOrder = order;
  line.frustumCulled = false;
  return line;
}

function boxEdgePoints(b: THREE.Box3): THREE.Vector3[] {
  const { min, max } = b;
  const c = (i: number) =>
    new THREE.Vector3(i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z);
  const pairs = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  return pairs.flatMap(([a, b2]) => [c(a), c(b2)]);
}

/** A soft round ground that fades into the page, so the workcell floats in the dark. */
function groundTexture(): THREE.Texture {
  const s = 256;
  const cv = document.createElement("canvas");
  cv.width = cv.height = s;
  const g = cv.getContext("2d")!;
  const grad = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
  grad.addColorStop(0, "rgba(255,255,255,1)");
  grad.addColorStop(0.3, "rgba(255,255,255,0.6)");
  grad.addColorStop(0.65, "rgba(255,255,255,0.12)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grad;
  g.fillRect(0, 0, s, s);
  const t = new THREE.CanvasTexture(cv);
  return t;
}

function fmtCm(cm: number): string {
  return `${cm.toFixed(1)} cm`;
}

const CAMERA_WORD: Record<string, string> = { front: "front", overhead: "overhead", gripper: "gripper" };

// ---- the world ----------------------------------------------------------------------------------

export type World = StageAPI & {
  /** The scene on stage now. */
  readonly current: SceneRef | null;
  /** When a chapter last moved something on the stage (clock ms), so the words don't override it. */
  lastUse(): number;
  /** Film mode renders at a pixel ratio of 2, so a zoomed stage stays sharp. */
  setFilm(on: boolean): void;
  onDrag(f: () => void): void;
  /** WebGL went away (a lost context): the caller shows the still in its place. */
  onLost(f: () => void): void;
  dispose(): void;
};

export function createWorld(host: HTMLElement, labels: HTMLElement, veil: HTMLElement): World {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0x000000, 0);
  let film = false;
  const dpr = () => (film ? 2 : Math.min(window.devicePixelRatio || 1, 2));
  renderer.setPixelRatio(dpr());
  const canvas = renderer.domElement;
  canvas.style.touchAction = "pan-y";
  host.appendChild(canvas);

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(GROUND, 5, 14);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 0.32;

  const camera = new THREE.PerspectiveCamera(30, 1, 0.01, 60);

  // Light: a pool of key light on the table, a dim cool rim, a little fill. Local only.
  const key = new THREE.SpotLight(0xfff4e6, 3.2, 0, 0.5, 0.75, 0);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  key.shadow.camera.near = 0.5;
  key.shadow.camera.far = 8;
  scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(0x9db4d6, 0.55);
  scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xc8d2e6, 0x0b0d12, 0.28));

  const groundMat = new THREE.MeshStandardMaterial({
    color: 0x0c0e13,
    envMapIntensity: 0.15,
    roughness: 0.92,
    metalness: 0,
    transparent: true,
    alphaMap: groundTexture(),
    depthWrite: false,
  });
  const ground = new THREE.Mesh(new THREE.CircleGeometry(3.2, 96), groundMat);
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  // Overlays live in their own groups so clear() is cheap.
  const marksGroup = new THREE.Group();
  const linesGroup = new THREE.Group();
  scene.add(marksGroup, linesGroup);

  // The lens: the camera's own picture on a card at the mouth of its outline.
  const lensMat = new THREE.MeshBasicMaterial({
    transparent: true,
    opacity: 0,
    depthTest: false,
    depthWrite: false,
    toneMapped: false,
    fog: false,
  });
  const lensCard = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), lensMat);
  lensCard.renderOrder = 10; // over the scene, under the marks and lines
  lensCard.visible = false;
  const lensGroup = new THREE.Group();
  lensGroup.add(lensCard);
  scene.add(lensGroup);

  // ---- state ----
  const cache = new Map<string, Promise<Loaded>>();
  const texCache = new Map<string, Promise<THREE.Texture>>();
  const poseFiles = new Map<string, Promise<PoseFile | null>>();
  let cur: Loaded | null = null;
  let loadToken = 0;
  let dirty = true;
  let disposed = false;
  let dimLevel = 0;
  let lensCam: Camera | null = null;
  let lensOpacity = 0;
  let camsLit = 0; // 0 faint .. 1 lit
  let insetRect: { x: number; y: number; w: number; h: number } | null = null;
  let zoomK = 1;
  const labelEls: Array<{ el: HTMLElement; at: () => THREE.Vector3 | null; below?: boolean; mid?: boolean }> = [];
  const lineMats = new Set<LineMaterial>();
  const camCancel = { fn: null as null | (() => void), resolve: null as null | (() => void) };
  let orbitStop: (() => void) | null = null;
  let dragCb: (() => void) | null = null;
  const camState: CamState = {
    pos: new THREE.Vector3(2, 1.6, 2),
    target: new THREE.Vector3(0, 0.75, 0),
    quat: new THREE.Quaternion(),
    fov: 30,
    shift: 0,
  };
  const invalidate = () => {
    dirty = true;
  };

  const gltf = new GLTFLoader();
  gltf.setMeshoptDecoder(MeshoptDecoder);
  const texLoader = new THREE.TextureLoader();

  // ---- size ----
  function resize() {
    const w = host.clientWidth || window.innerWidth;
    const h = host.clientHeight || window.innerHeight;
    renderer.setPixelRatio(dpr());
    renderer.setSize(w, h, false);
    for (const m of lineMats) m.resolution.set(w, h);
    for (const m of rimMats) m.uniforms.uRes.value.set(w, h);
    applyCamera();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(host);

  function size() {
    return { w: host.clientWidth || window.innerWidth, h: host.clientHeight || window.innerHeight };
  }

  function trackMat(m: LineMaterial) {
    const { w, h } = size();
    m.resolution.set(w, h);
    lineMats.add(m);
  }

  function applyCamera() {
    const { w, h } = size();
    camera.position.copy(camState.pos);
    camera.quaternion.copy(camState.quat);
    // the guide's zoom narrows the lens, so an eye view still lines up with its picture
    camera.fov = zoomK === 1 ? camState.fov : THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(camState.fov) / 2) / zoomK));
    const shift = w > h * 1.15 ? camState.shift : 0;
    if (insetRect && insetRect.w > 10 && insetRect.h > 10) {
      camera.aspect = insetRect.w / insetRect.h;
      camera.setViewOffset(insetRect.w, insetRect.h, -insetRect.x, -insetRect.y, w, h);
    } else if (Math.abs(shift) > 1e-4) {
      camera.aspect = w / Math.max(1, h);
      camera.setViewOffset(w, h, -shift * w, 0, w, h);
    } else {
      camera.aspect = w / Math.max(1, h);
      camera.clearViewOffset();
    }
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    invalidate();
  }

  // ---- loading ----
  function sceneUrl(ref: SceneRef) {
    return `/${ref.pack}/${ref.sceneId}`;
  }

  async function build(ref: SceneRef): Promise<Loaded> {
    const base = sceneUrl(ref);
    const res = await fetch(`${base}/scene.json`);
    if (!res.ok) throw new Error(`scene ${ref.sceneId}`);
    const data = (await res.json()) as SceneData;
    const root = new THREE.Group();
    root.visible = false;
    const objects = new Map<string, ObjNode>();
    const gripper: THREE.Object3D[] = [];
    const gripperRef: THREE.Matrix4[] = [];
    const tableY = data.table?.height ?? 0.75;
    if (data.gltf) {
      const g = await gltf.loadAsync(`${base}/${data.gltf}`);
      const model = g.scene;
      model.updateMatrixWorld(true);
      model.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) {
          m.castShadow = true;
          m.receiveShadow = true;
        }
      });
      for (const child of [...model.children]) {
        if ((child as THREE.Camera).isCamera) {
          model.remove(child);
          continue;
        }
        if (child.name.startsWith("gripper_")) {
          child.matrixAutoUpdate = false;
          child.updateMatrix();
          gripper.push(child);
          gripperRef.push(child.matrix.clone());
        }
      }
      for (const o of data.objects) {
        const node = model.getObjectByName(o.id);
        if (!node) continue;
        node.updateMatrix();
        node.matrixAutoUpdate = false;
        const ref = node.matrix.clone();
        const refPose = o.position && o.rotation ? { position: o.position, rotation: o.rotation } : null;
        const after = refPose
          ? blenderMatrix(refPose).invert().multiply(C_INV).multiply(ref)
          : null;
        // bounds in the node's own frame
        const inv = node.matrixWorld.clone().invert();
        const localBox = new THREE.Box3();
        node.traverse((d) => {
          const mesh = d as THREE.Mesh;
          if (!mesh.isMesh || !mesh.geometry) return;
          mesh.geometry.computeBoundingBox();
          const bb = mesh.geometry.boundingBox!.clone();
          bb.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, mesh.matrixWorld));
          localBox.union(bb);
        });
        objects.set(o.id, { node, ref, refPose, after, localBox, name: o.name });
      }
      root.add(model);
    }
    const tip = data.gripper.tip ? blenderToThree(data.gripper.tip.position) : new THREE.Vector3(0, tableY + 0.3, 0);

    // The cameras' outlines: faint at rest, lit on demand.
    const rigs = new Map<string, Rig>();
    let gripperRig: THREE.Group | null = null;
    for (const cam of data.cameras) {
      const pose = cameraPose(cam);
      const corners = frustumCorners(cam, 0.16);
      if (!pose || !corners) continue;
      const c = blenderToThree(pose.centerBlender);
      const k = corners.map((p) => blenderToThree(p));
      const pts = [c, k[0], c, k[1], c, k[2], c, k[3], k[0], k[1], k[1], k[2], k[2], k[3], k[3], k[0]];
      const line = fatLines(pts, RIG, 1, 0.13, 5);
      trackMat(line.material);
      const group = new THREE.Group();
      group.add(line);
      root.add(group);
      const label = document.createElement("span");
      label.textContent = CAMERA_WORD[cam.camera_id] ?? cam.camera_id;
      styleLabel(label, "rig");
      label.style.opacity = "0";
      if (cam.camera_id === "gripper" || cam.rig === "gripper") gripperRig = group;
      rigs.set(cam.camera_id, { cam, group, line, pose, label });
    }
    scene.add(root);
    return {
      key: `${ref.pack}/${ref.sceneId}`,
      ref,
      data,
      root,
      objects,
      gripper,
      gripperRef,
      gripperRig,
      tip,
      tableY,
      rigs,
      base,
    };
  }

  function get(ref: SceneRef): Promise<Loaded> {
    const k = `${ref.pack}/${ref.sceneId}`;
    let p = cache.get(k);
    if (!p) {
      p = build(ref);
      cache.set(k, p);
      p.catch(() => cache.delete(k));
    }
    return p;
  }

  function texture(url: string): Promise<THREE.Texture> {
    let p = texCache.get(url);
    if (!p) {
      p = texLoader.loadAsync(url).then((t) => {
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = 4;
        return t;
      });
      texCache.set(url, p);
    }
    return p;
  }

  let manifest: Promise<Record<string, string[]>> | null = null;
  async function poses(kind: "settle" | "slide", sceneId: string): Promise<PoseFile | null> {
    // ask only for files the manifest lists, so the page never logs a missing file
    manifest ??= fetch("/site/media/stage/index.json")
      .then((r) => (r.ok ? (r.json() as Promise<Record<string, string[]>>) : {}))
      .catch(() => ({}));
    const have = (await manifest)[kind] ?? [];
    if (!have.includes(sceneId)) return null;
    const url = `/site/media/stage/${kind}_${sceneId}.json`;
    let p = poseFiles.get(url);
    if (!p) {
      p = fetch(url)
        .then((r) => (r.ok ? (r.json() as Promise<PoseFile>) : null))
        .catch(() => null);
      poseFiles.set(url, p);
    }
    return p;
  }

  function show(l: Loaded) {
    if (cur && cur !== l) {
      cur.root.visible = false;
      for (const r of cur.rigs.values()) r.label.remove();
    }
    cur = l;
    l.root.visible = true;
    for (const r of l.rigs.values()) labels.appendChild(r.label);
    const tableY = l.tableY;
    // key light from the scene's own key light direction (Blender azimuth/elevation)
    const kl = (l.data.lighting as unknown as { key_light?: { azimuth_deg?: number; elevation_deg?: number } })
      .key_light;
    const az = THREE.MathUtils.degToRad(kl?.azimuth_deg ?? 150);
    const el = THREE.MathUtils.degToRad(Math.max(45, kl?.elevation_deg ?? 65));
    const dirB = new THREE.Vector3(Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el));
    const dir = blenderToThree(dirB).normalize();
    key.position.set(0, tableY, 0).addScaledVector(dir, 3.2);
    key.target.position.set(0, tableY, 0);
    const span = Math.max(...(l.data.table?.size_xy ?? [1.2, 0.8]));
    key.angle = Math.atan((span * 0.62) / 3.2) + 0.08;
    const sc = key.shadow.camera as THREE.PerspectiveCamera;
    sc.updateProjectionMatrix();
    rim.position.set(0, tableY, 0).addScaledVector(dir.clone().setY(-dir.y * 0.3).negate().normalize(), 3).setY(tableY + 1.4);
    setCamsLit(camsLit);
    invalidate();
  }

  // ---- shots ----
  function pivot(): THREE.Vector3 {
    return new THREE.Vector3(0, cur?.tableY ?? 0.75, 0);
  }

  function eyeState(id: string): CamState | null {
    const r = cur?.rigs.get(id);
    if (!r) return null;
    const pose = cameraPose(r.cam)!;
    const f = pose.forward;
    const tableY = cur!.tableY;
    let t = f.y < -1e-3 ? (tableY - pose.position.y) / f.y : 1;
    t = Math.min(Math.max(t, 0.2), 5);
    // the gripper's camera rides with the gripper
    const off = r.group.position.clone();
    const pos = pose.position.clone().add(off);
    return {
      pos,
      target: pos.clone().addScaledVector(f, t),
      quat: pose.quaternion.clone(),
      fov: pose.fov,
      shift: 0,
    };
  }

  function frontAz(): number {
    const r = cur?.rigs.get("front") ?? [...(cur?.rigs.values() ?? [])][0];
    if (!r) return 0.3;
    return sph(r.pose.position, pivot()).az;
  }

  function orbitState(az: number, el: number, r: number, lift: number, fov: number, shift = 0, at?: THREE.Vector3): CamState {
    const target = (at ?? pivot()).clone().add(new THREE.Vector3(0, lift, 0));
    const pos = fromSph(target, r, az, el);
    return { pos, target, quat: lookQuat(pos, target), fov, shift };
  }

  /** The centre of what is marked or measured now, if anything. */
  function subject(): THREE.Vector3 | null {
    if (!cur) return null;
    const pts: THREE.Vector3[] = [];
    for (const m of lineSpecs) {
      if (m.from === "gripper") pts.push(tipNow());
      const o = cur.objects.get(m.toObject);
      if (o) pts.push(objWorldBox(o).getCenter(new THREE.Vector3()));
    }
    for (const id of markIds) {
      const o = cur.objects.get(id);
      if (o) pts.push(objWorldBox(o).getCenter(new THREE.Vector3()));
    }
    // the gripper is always part of what is marked: it asks, and it travels
    if (pts.length && cur.gripper.length && !lineSpecs.length) pts.push(tipNow());
    if (!pts.length) return null;
    const c = new THREE.Vector3();
    pts.forEach((p) => c.add(p));
    return c.multiplyScalar(1 / pts.length);
  }

  function shotState(name: ShotName, camId?: Camera): CamState {
    const az0 = frontAz();
    // every framing scales with the table: the workcell is 1.2 m, the real mat 0.4 m
    const span = Math.max(...(cur?.data.table?.size_xy ?? [1.2, 0.8]));
    const f = THREE.MathUtils.clamp(span / 1.2, 0.6, 1.5);
    switch (name) {
      case "eye_front":
      case "eye_overhead":
      case "eye_gripper":
        return eyeState(camId ?? (name.slice(4) as Camera)) ?? orbitState(az0, 0.6, 1.4 * f, 0, 34);
      case "pullback": {
        // out of the robot's eye to a three-quarter view from its left, framing what is measured
        const from = lensCam ?? camId ?? "front";
        const r = cur?.rigs.get(from);
        const az = r ? sph(r.pose.position, pivot()).az : az0;
        const sub = subject();
        if (sub) return orbitState(az - 0.62, 0.5, 1.5 * f, 0.02 * f, 32, 0, sub);
        // else the gripper's tip over the table, where a measure will start; or the table itself
        const tip = tipNow();
        const at = cur?.gripper.length
          ? new THREE.Vector3(tip.x * 0.7, (cur?.tableY ?? 0.75) + 0.08, tip.z * 0.7)
          : pivot();
        return orbitState(az - 0.62, 0.55, 1.5 * f, 0, 32, 0, at);
      }
      case "orbit":
        return orbitState(sph(camState.pos, pivot()).az, 0.42, 2.55 * f, 0.1 * f, 30, 0.18);
      case "top": {
        const target = pivot();
        const pos = target.clone().add(new THREE.Vector3(0, span * 1.75, 0.001));
        return { pos, target, quat: lookQuat(pos, target), fov: 32, shift: 0 };
      }
      case "cameras":
        return orbitState(az0 - 0.95, 0.3, 3.9 * f, 0.46 * f, 30, 0.2);
      case "arrival":
      default:
        // the workcell in the right of the frame, calm dark space at the left for the words
        return orbitState(az0 - 0.6, 0.36, 2.85 * span + 0.1, 0.16 * f, 30, 0.27);
    }
  }

  function setCam(s: CamState) {
    camState.pos.copy(s.pos);
    camState.target.copy(s.target);
    camState.quat.copy(s.quat);
    camState.fov = s.fov;
    camState.shift = s.shift;
    applyCamera();
    hideActiveRig();
    updateLensCard();
  }

  function stopCamera() {
    camCancel.fn?.();
    camCancel.fn = null;
    const r = camCancel.resolve;
    camCancel.resolve = null;
    r?.();
    orbitStop?.();
    orbitStop = null;
  }

  /** Move the camera to a state on the clock: an arc about the table, one calm move. */
  function moveTo(end: CamState, dur: number, onK?: (k: number) => void): Promise<void> {
    stopCamera();
    const start: CamState = {
      pos: camState.pos.clone(),
      target: camState.target.clone(),
      quat: camState.quat.clone(),
      fov: camState.fov,
      shift: camState.shift,
    };
    const pv = pivot();
    const a = sph(start.pos, pv);
    const b = sph(end.pos, pv);
    const dAz = angDelta(a.az, b.az);
    const d0 = lookQuat(start.pos, start.target).invert().multiply(start.quat);
    const d1 = lookQuat(end.pos, end.target).invert().multiply(end.quat);
    const near = start.pos.distanceTo(end.pos) < 1e-4 && start.quat.angleTo(end.quat) < 1e-4;
    const done = new Promise<void>((resolve) => {
      camCancel.resolve = resolve;
      let fin = false;
      const stop = tween({
        dur: near ? 0 : dur,
        ease: ease.inOut,
        onUpdate: (k) => {
          if (k >= 1) {
            setCam(end);
          } else {
            const pos = fromSph(pv, a.r + (b.r - a.r) * k, a.az + dAz * k, a.el + (b.el - a.el) * k);
            const target = start.target.clone().lerp(end.target, k);
            const q = lookQuat(pos, target).multiply(d0.clone().slerp(d1, k));
            setCam({
              pos,
              target,
              quat: q,
              fov: start.fov + (end.fov - start.fov) * k,
              shift: start.shift + (end.shift - start.shift) * k,
            });
          }
          onK?.(k);
        },
        onDone: () => {
          fin = true;
          camCancel.fn = null;
          camCancel.resolve = null;
          resolve();
        },
      });
      if (!fin) camCancel.fn = stop;
    });
    camDone = done;
    return done;
  }
  let camDone: Promise<void> | null = null;

  function startOrbit() {
    if (reducedMotion()) return;
    const pv = pivot().add(new THREE.Vector3(0, 0.08, 0));
    const s0 = sph(camState.pos, pv);
    const t0 = now();
    const w = (2 * Math.PI) / 70000; // one turn in 70 s
    orbitStop = onFrame((t) => {
      const pos = fromSph(pv, s0.r, s0.az + w * (t - t0), s0.el);
      setCam({ pos, target: pv, quat: lookQuat(pos, pv), fov: camState.fov, shift: camState.shift });
    });
  }

  // ---- the lens ----
  function updateLensCard() {
    if (!cur || !lensCam) {
      lensCard.visible = false;
      return;
    }
    const r = cur.rigs.get(lensCam);
    if (!r) {
      lensCard.visible = false;
      return;
    }
    const cam = r.cam;
    const [w, h] = cam.resolution ?? cam.image_size ?? [1024, 768];
    const K = cam.K!;
    const d = 0.05;
    lensGroup.position.copy(r.pose.position).add(r.group.position);
    lensGroup.quaternion.copy(r.pose.quaternion);
    lensCard.scale.set((w / K[0][0]) * d, (h / K[1][1]) * d, 1);
    lensCard.position.set(((w / 2 - K[0][2]) / K[0][0]) * d, -((h / 2 - K[1][2]) / K[1][1]) * d, -d);
    lensMat.opacity = lensOpacity * (1 - dimLevel);
    lensCard.visible = lensOpacity > 0.001;
  }

  async function lensTexture(camId: Camera): Promise<void> {
    if (!cur) return;
    const r = cur.rigs.get(camId);
    const img = r?.cam.image;
    if (!img) return;
    const t = await texture(`${cur.base}/${img}`);
    lensMat.map = t;
    lensMat.needsUpdate = true;
  }

  // ---- overlays: labels ----
  function styleLabel(el: HTMLElement, kind: Role | "rig" | "len", role?: Role) {
    const s = el.style;
    s.position = "absolute";
    s.left = "0";
    s.top = "0";
    s.whiteSpace = "nowrap";
    s.pointerEvents = "none";
    s.fontFamily = "var(--font-text)";
    s.lineHeight = "1.25";
    s.willChange = "transform";
    if (kind === "rig") {
      s.fontSize = "12px";
      s.letterSpacing = "0.08em";
      s.textTransform = "uppercase";
      s.color = "var(--ink-2)";
      s.padding = "3px 8px";
      s.borderRadius = "2px";
      s.background = "rgba(11,13,18,0.78)";
      return;
    }
    if (kind === "len") {
      const c = ROLE_HEX[role ?? "evidence"];
      s.fontFamily = "var(--font-mono)";
      s.fontSize = "13px";
      s.fontWeight = "500";
      s.padding = "2px 8px";
      s.borderRadius = "2px";
      s.background = role === "evidence" ? "rgba(11,13,18,0.85)" : c;
      s.color = role === "evidence" ? "var(--ink)" : "#fff";
      s.border = role === "evidence" ? "1px solid var(--hairline-2)" : "none";
      s.boxShadow = "0 2px 10px rgba(0,0,0,0.5)";
      return;
    }
    s.fontSize = "14px";
    s.padding = "4px 10px 5px";
    s.background = "rgba(11,13,18,0.82)";
    s.borderLeft = `3px solid ${ROLE_HEX[kind]}`;
    s.color = "var(--ink)";
    s.boxShadow = "0 2px 12px rgba(0,0,0,0.45)";
  }

  const _v = new THREE.Vector3();
  function placeLabels() {
    const { w, h } = size();
    const place = (el: HTMLElement, p: THREE.Vector3 | null, below?: boolean, mid?: boolean, side?: boolean) => {
      if (!p) {
        el.style.visibility = "hidden";
        return;
      }
      _v.copy(p).project(camera);
      if (_v.z > 1 || _v.z < -1) {
        el.style.visibility = "hidden";
        return;
      }
      const x = ((_v.x + 1) / 2) * w;
      const y = ((1 - _v.y) / 2) * h;
      // a label never shows through the story's own panels: hidden where words or a panel cover it
      const lw = el.offsetWidth;
      const lh = el.offsetHeight;
      const cx = side ? x + 18 + lw / 2 : x;
      const cy = mid || side ? y : below ? y + 10 + lh / 2 : y - 10 - lh / 2;
      const hidden = covered(x, y) || covered(cx, cy);
      el.style.visibility = hidden ? "hidden" : "visible";
      const dy = mid || side ? "-50%" : below ? "10px" : "calc(-100% - 10px)";
      const dx = side ? "18px" : "-50%";
      el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(${dx}, ${dy})`;
    };
    for (const l of labelEls) place(l.el, l.at(), l.below, l.mid);
    if (cur) {
      for (const r of cur.rigs.values()) {
        const p = r.pose.position.clone().add(r.group.position);
        place(r.label, p, false, false, true);
      }
    }
  }

  /** Is the story's own content (words, a control, a panel with a background) at this point? */
  function covered(x: number, y: number): boolean {
    const el = document.elementFromPoint(x, y);
    return !!el && blocks(el);
  }
  function blocks(t: Element): boolean {
    if (t === canvas || host.contains(t)) return false;
    if (t.closest("[data-stage-drag]")) return false;
    // something faded out (a picture that has given way to the 3D world) hides nothing
    for (let n: Element | null = t; n && n !== document.body; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (parseFloat(cs.opacity) < 0.05 || cs.visibility === "hidden") return false;
    }
    if (t.closest(CONTENT)) return true;
    for (let n: Element | null = t; n && n !== document.body && n !== document.documentElement; n = n.parentElement) {
      const cs = getComputedStyle(n);
      const bg = cs.backgroundColor;
      const m = bg.match(/rgba?\(([^)]+)\)/);
      const alpha = m ? (m[1].split(",")[3] !== undefined ? parseFloat(m[1].split(",")[3]) : 1) : 0;
      if (alpha > 0.05 || (cs.backgroundImage && cs.backgroundImage !== "none")) return true;
      if (n instanceof HTMLElement) {
        for (const c of Array.from(n.childNodes)) if (c.nodeType === 3 && c.textContent?.trim()) return true;
      }
    }
    return false;
  }

  // ---- object geometry helpers ----
  function objWorldBox(o: ObjNode): THREE.Box3 {
    return o.localBox.clone().applyMatrix4(o.node.matrixWorld);
  }

  function anchor(o: ObjNode, below: boolean): THREE.Vector3 {
    const b = objWorldBox(o);
    const c = b.getCenter(new THREE.Vector3());
    return new THREE.Vector3(c.x, below ? b.min.y : b.max.y, c.z);
  }

  /** The object's own surfaces: not the outlines and rims drawn on it. */
  function isSolid(d: THREE.Object3D): d is THREE.Mesh {
    const m = d as THREE.Mesh & { isLineSegments2?: boolean };
    return !!m.isMesh && !m.isLineSegments2 && !m.userData.vtfMark;
  }

  function nearestPoint(o: ObjNode, p: THREE.Vector3): THREE.Vector3 {
    let best = new THREE.Vector3();
    let bd = Infinity;
    const v = new THREE.Vector3();
    o.node.traverse((d) => {
      const mesh = d as THREE.Mesh;
      if (!isSolid(mesh)) return;
      const pos = mesh.geometry.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
        const dd = v.distanceToSquared(p);
        if (dd < bd) {
          bd = dd;
          best = v.clone();
        }
      }
    });
    if (bd === Infinity) best = objWorldBox(o).clampPoint(p, new THREE.Vector3());
    return best;
  }

  function tipNow(): THREE.Vector3 {
    if (!cur) return new THREE.Vector3();
    return cur.tip.clone().add(gripperOffset);
  }

  // ---- the camera the visitor looks through hides its own outline ----
  function hideActiveRig() {
    if (!cur) return;
    for (const r of cur.rigs.values()) {
      const c = r.pose.position.clone().add(r.group.position);
      r.line.visible = c.distanceTo(camState.pos) > 0.03;
    }
  }

  // ---- marks ----
  let markIds: string[] = [];
  type Rim = { mat: THREE.ShaderMaterial; alt: LineMaterial | null };
  const rimMats = new Set<THREE.ShaderMaterial>();
  /** A constant-width outline drawn from the object's own surface, pushed out along its
   * silhouette in screen space (back faces only, depth-tested, so what hides it hides the rim). */
  function rimMaterial(color: string, width: number, order: number): Rim {
    const { w, h } = size();
    const mat = new THREE.ShaderMaterial({
      uniforms: {
        uColor: { value: new THREE.Color(color) },
        uOpacity: { value: 0 },
        uWidth: { value: width },
        uRes: { value: new THREE.Vector2(w, h) },
      },
      vertexShader: `
        uniform float uWidth;
        uniform vec2 uRes;
        void main() {
          vec4 clip = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          vec4 c0 = projectionMatrix * modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0);
          vec3 nv = normalize(normalMatrix * normal);
          vec2 nd = (projectionMatrix * vec4(nv, 0.0)).xy;
          vec2 rd = clip.xy / clip.w - c0.xy / c0.w;
          vec2 dir = normalize(nd + 1e-6) + 0.6 * normalize(rd + 1e-6);
          dir = normalize(dir * uRes + 1e-6);
          clip.xy += dir / uRes * 2.0 * uWidth * clip.w;
          gl_Position = clip;
        }`,
      fragmentShader: `
        uniform vec3 uColor;
        uniform float uOpacity;
        void main() {
          gl_FragColor = vec4(uColor, uOpacity);
          #include <colorspace_fragment>
        }`,
      side: THREE.BackSide,
      transparent: true,
      depthWrite: false,
      fog: false,
    });
    void order;
    rimMats.add(mat);
    return { mat, alt: null };
  }
  function setRim(r: Rim, o: number) {
    r.mat.uniforms.uOpacity.value = o;
    if (r.alt) r.alt.opacity = o;
  }

  let markItems: Array<{ mats: Rim[]; els: HTMLElement[] }> = [];
  function clearMarks() {
    for (const c of [...marksGroup.children]) {
      marksGroup.remove(c);
    }
    for (const o of cur?.objects.values() ?? []) {
      const drop: THREE.Object3D[] = [];
      o.node.traverse((c) => {
        if (c.userData.vtfMark) drop.push(c);
      });
      drop.forEach((c) => c.parent?.remove(c));
    }
    for (const m of markItems) {
      m.mats.forEach((x) => {
        rimMats.delete(x.mat);
        x.mat.dispose();
        if (x.alt) {
          lineMats.delete(x.alt);
          x.alt.dispose();
        }
      });
      m.els.forEach((e) => removeLabel(e));
    }
    markItems = [];
  }

  function removeLabel(el: HTMLElement) {
    const i = labelEls.findIndex((l) => l.el === el);
    if (i >= 0) labelEls.splice(i, 1);
    el.remove();
  }

  function mark(marks: Mark[]) {
    clearMarks();
    markIds = marks.map((m) => m.objectId);
    setCamsLit(camsLit);
    if (!cur) return;
    for (const mk of marks) {
      const o = cur.objects.get(mk.objectId);
      if (!o) continue;
      // the object's own silhouette, traced in its role colour over a dark halo
      const w = mk.role === "evidence" ? 1.6 : 2.6;
      const haloMat = rimMaterial(HALO, w + 2.8, 20);
      const lineMat = rimMaterial(ROLE_HEX[mk.role], w, 21);
      const solids: THREE.Mesh[] = [];
      o.node.traverse((d) => {
        if (isSolid(d) && (d as THREE.Mesh).geometry.attributes.normal) solids.push(d as THREE.Mesh);
      });
      if (solids.length) {
        for (const m of solids) {
          for (const [rm, order] of [[haloMat.mat, 20], [lineMat.mat, 21]] as const) {
            const rim = new THREE.Mesh(m.geometry, rm);
            rim.renderOrder = order;
            rim.userData.vtfMark = true;
            rim.frustumCulled = false;
            m.add(rim);
          }
        }
      } else {
        // no surface normals: fall back to the object's box
        const box = o.localBox.clone();
        const sc = new THREE.Vector3();
        o.node.matrixWorld.decompose(new THREE.Vector3(), new THREE.Quaternion(), sc);
        box.expandByVector(new THREE.Vector3(0.008 / sc.x, 0.008 / sc.y, 0.008 / sc.z));
        const pts = boxEdgePoints(box);
        const bh = fatLines(pts, HALO, w + 2.8, 0, 20);
        const bl = fatLines(pts, ROLE_HEX[mk.role], w, 0, 21);
        bh.userData.vtfMark = bl.userData.vtfMark = true;
        o.node.add(bh, bl);
        trackMat(bh.material);
        trackMat(bl.material);
        haloMat.alt = bh.material;
        lineMat.alt = bl.material;
      }
      const el = document.createElement("span");
      styleLabel(el, mk.role);
      const name = document.createElement("span");
      name.textContent = mk.label;
      el.appendChild(name);
      if (mk.role === "truth" && !/true answer/i.test(mk.label)) {
        const sub = document.createElement("span");
        sub.textContent = "true answer";
        sub.style.display = "block";
        sub.style.fontSize = "11px";
        sub.style.letterSpacing = "0.08em";
        sub.style.textTransform = "uppercase";
        sub.style.color = ROLE_INK.truth;
        el.appendChild(sub);
      }
      el.style.opacity = "0";
      labels.appendChild(el);
      const below = mk.role === "shortcut";
      labelEls.push({ el, at: () => anchor(o, below), below });
      const item = { mats: [haloMat, lineMat], els: [el] };
      markItems.push(item);
      tween({
        dur: DUR.quick,
        ease: ease.out,
        onUpdate: (k) => {
          setRim(haloMat, 0.8 * k);
          setRim(lineMat, k);
          el.style.opacity = String(k);
          invalidate();
        },
      });
    }
    invalidate();
  }

  // ---- measured lines ----
  let lineSpecs: Measure[] = [];
  let lineItems: Array<{ dispose: () => void }> = [];
  function clearLines() {
    for (const it of lineItems) it.dispose();
    lineItems = [];
  }

  function drawLines(grow: boolean) {
    clearLines();
    if (!cur) return;
    scene.updateMatrixWorld(true);
    lineSpecs.forEach((m, i) => {
      const to = cur!.objects.get(m.toObject);
      if (!to) return;
      let a: THREE.Vector3;
      if (m.from === "gripper") a = tipNow();
      else {
        const fo = cur!.objects.get(m.from.objectId);
        if (!fo) return;
        a = nearestPoint(fo, objWorldBox(to).getCenter(new THREE.Vector3()));
      }
      const b = nearestPoint(to, a);
      const color = ROLE_HEX[m.role];
      const halo = fatLines([a, a.clone()], HALO, 7, 0.7, 30);
      const line = fatLines([a, a.clone()], color, 3.5, 1, 31);
      trackMat(halo.material);
      trackMat(line.material);
      const dotGeo = new THREE.SphereGeometry(0.0065, 16, 10);
      const dotMat = new THREE.MeshBasicMaterial({ color, depthTest: false, toneMapped: false, fog: false });
      const dotA = new THREE.Mesh(dotGeo, dotMat);
      const dotB = new THREE.Mesh(dotGeo, dotMat);
      dotA.position.copy(a);
      dotB.position.copy(b);
      dotA.renderOrder = dotB.renderOrder = 32;
      dotB.visible = false;
      linesGroup.add(halo, line, dotA, dotB);
      const el = document.createElement("span");
      styleLabel(el, "len", m.role);
      el.textContent = m.label ? `${m.label} · ${fmtCm(m.cm)}` : fmtCm(m.cm);
      el.style.opacity = "0";
      labels.appendChild(el);
      const midp = a.clone().lerp(b, 0.62); // nearer the object, so two lines' lengths never collide
      labelEls.push({ el, at: () => midp, mid: true });
      const set = (k: number) => {
        const e = a.clone().lerp(b, k);
        const arr = [a.x, a.y, a.z, e.x, e.y, e.z];
        halo.geometry.setPositions(arr);
        line.geometry.setPositions(arr);
        dotB.visible = k >= 1;
        el.style.opacity = String(Math.max(0, (k - 0.7) / 0.3));
        invalidate();
      };
      let cancel = () => {};
      if (grow) cancel = tween({ dur: DUR.beat, delay: i * 260, ease: ease.inOut, onUpdate: set });
      else set(1);
      lineItems.push({
        dispose: () => {
          cancel();
          linesGroup.remove(halo, line, dotA, dotB);
          halo.geometry.dispose();
          line.geometry.dispose();
          lineMats.delete(halo.material);
          lineMats.delete(line.material);
          halo.material.dispose();
          line.material.dispose();
          dotGeo.dispose();
          dotMat.dispose();
          removeLabel(el);
        },
      });
    });
    invalidate();
  }

  // ---- the gripper's travel ----
  const gripperOffset = new THREE.Vector3();
  let gripperCancel: (() => void) | null = null;
  function setGripper(off: THREE.Vector3) {
    if (!cur) return;
    gripperOffset.copy(off);
    const T = new THREE.Matrix4().makeTranslation(off.x, off.y, off.z);
    cur.gripper.forEach((n, i) => {
      n.matrix.multiplyMatrices(T, cur!.gripperRef[i]);
      n.matrixWorldNeedsUpdate = true;
    });
    cur.gripperRig?.position.copy(off);
    invalidate();
  }

  function moveGripper(target: THREE.Vector3, dur: number): Promise<void> {
    gripperCancel?.();
    const from = gripperOffset.clone();
    const lift = from.distanceTo(target) > 0.02 ? 0.07 : 0;
    return new Promise((resolve) => {
      let fin = false;
      const stop = tween({
        dur,
        ease: ease.inOut,
        onUpdate: (k) => {
          const o = from.clone().lerp(target, k);
          o.y += Math.sin(Math.PI * k) * lift;
          setGripper(o);
        },
        onDone: () => {
          fin = true;
          gripperCancel = null;
          resolve();
        },
      });
      if (!fin) gripperCancel = stop;
    });
  }

  // ---- object poses (settle, slide, home) ----
  function setObjPose(o: ObjNode, p: Pose | null) {
    if (!p || !o.after) {
      o.node.matrix.copy(o.ref);
    } else {
      o.node.matrix.multiplyMatrices(C, blenderMatrix(p)).multiply(o.after);
    }
    o.node.matrixWorldNeedsUpdate = true;
  }

  let poseCancel: (() => void) | null = null;
  let poseResolve: (() => void) | null = null;
  function stopPoses() {
    poseCancel?.();
    poseCancel = null;
    const r = poseResolve;
    poseResolve = null;
    r?.();
  }
  function animatePoses(
    from: Record<string, Pose>,
    to: Record<string, Pose>,
    dur: number,
    opts: { stagger?: number; fall?: boolean } = {},
  ): Promise<void> {
    stopPoses();
    const l = cur;
    if (!l) return Promise.resolve();
    // only the objects this scene has, posed in this scene (a later load stops the tween)
    const nodes = Object.keys(to)
      .filter((id) => from[id] && l.objects.has(id))
      .map((id) => ({ id, node: l.objects.get(id)! }));
    const stagger = opts.stagger ?? 0;
    return new Promise((resolve) => {
      poseResolve = resolve;
      let fin = false;
      const stop = tween({
        dur,
        ease: ease.linear,
        onUpdate: (x) => {
          if (cur !== l) return;
          nodes.forEach(({ id, node }, i) => {
            const d0 = nodes.length > 1 ? (i / (nodes.length - 1)) * stagger : 0;
            const local = THREE.MathUtils.clamp((x - d0) / (1 - stagger), 0, 1);
            const kp = opts.fall ? ease.in(local) : ease.inOut(local);
            setObjPose(node, lerpPose(from[id], to[id], kp, ease.inOut(local)));
          });
          invalidate();
        },
        onDone: () => {
          fin = true;
          poseCancel = null;
          poseResolve = null;
          resolve();
        },
      });
      if (!fin) poseCancel = stop;
    });
  }

  function refPoses(): Record<string, Pose> {
    const out: Record<string, Pose> = {};
    for (const [id, o] of cur?.objects ?? []) if (o.refPose) out[id] = o.refPose;
    return out;
  }

  function currentPoses(): Record<string, Pose> {
    // read back from the node matrices
    const out: Record<string, Pose> = {};
    for (const [id, o] of cur?.objects ?? []) {
      if (!o.after || !o.refPose) continue;
      const mb = new THREE.Matrix4()
        .multiplyMatrices(C_INV, o.node.matrix)
        .multiply(o.after.clone().invert());
      const p = new THREE.Vector3();
      const q = new THREE.Quaternion();
      mb.decompose(p, q, new THREE.Vector3());
      out[id] = { position: [p.x, p.y, p.z], rotation: [q.w, q.x, q.y, q.z] };
    }
    return out;
  }

  let slideState: "planned" | "measured" = "measured";

  // ---- the cameras' outlines ----
  function setCamsLit(k: number) {
    camsLit = k;
    if (!cur) return;
    for (const r of cur.rigs.values()) {
      // quiet while something is marked, unless the cameras are the subject
      const rest = markIds.length || lineSpecs.length ? 0 : 0.13;
      r.line.material.opacity = rest + (0.9 - rest) * k;
      r.line.material.linewidth = 1 + 0.8 * k;
      r.label.style.opacity = String(k);
    }
    invalidate();
  }
  let camsCancel: (() => void) | null = null;

  // ---- drag to turn ----
  let drag: { x: number; y: number; moved: number } | null = null;
  // The story sits above the canvas. A press on its empty space (a block with no words of its
  // own, nothing to press) turns the scene; a press on words or a control never does.
  const CONTENT =
    "button,a,input,select,textarea,label,summary,[role=button],[role=slider],[role=tab],[contenteditable]," +
    "p,h1,h2,h3,h4,h5,li,dt,dd,figure,img,svg,video,pre,code,table,blockquote,header,nav,dialog,aside";
  function emptySpace(t: EventTarget | null): boolean {
    if (t === canvas) return true;
    if (!(t instanceof Element)) return false;
    return !blocks(t);
  }
  const onDown = (e: PointerEvent) => {
    if (e.button !== 0 || dimLevel > 0.9 || e.pointerType === "touch") return;
    if (!emptySpace(e.target)) return;
    drag = { x: e.clientX, y: e.clientY, moved: 0 };
  };
  const onMove = (e: PointerEvent) => {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    drag.x = e.clientX;
    drag.y = e.clientY;
    drag.moved += Math.abs(dx) + Math.abs(dy);
    if (drag.moved < 3) return;
    if (drag.moved - Math.abs(dx) - Math.abs(dy) < 3) {
      // first real movement
      stopCamera();
      lastShot = "drag";
      dragCb?.();
    }
    window.getSelection()?.removeAllRanges();
    const tgt = camState.target.clone();
    const s = sph(camState.pos, tgt);
    const az = s.az - dx * 0.0042;
    const el = THREE.MathUtils.clamp(s.el + dy * 0.0028, 0.08, 1.45);
    const pos = fromSph(tgt, s.r, az, el);
    // the roll of an exact camera eases out as the visitor turns away from it
    const q = lookQuat(pos, tgt);
    setCam({ pos, target: tgt, quat: q, fov: camState.fov, shift: camState.shift * 0.9 });
    if (lensOpacity > 0) {
      lensOpacity = Math.max(0, lensOpacity - (Math.abs(dx) + Math.abs(dy)) / 140);
      if (lensOpacity === 0) lensCam = null;
      updateLensCard();
    }
  };
  const onUp = () => {
    drag = null;
  };
  window.addEventListener("pointerdown", onDown);
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
  window.addEventListener("pointercancel", onUp);

  // ---- the render loop: draws only when something changed ----
  let frame = 0;
  let lostCb: (() => void) | null = null;
  const onLost = (e: Event) => {
    e.preventDefault();
    liveFlag = false;
    lostCb?.();
  };
  canvas.addEventListener("webglcontextlost", onLost);
  // the page scrolling moves the panels over the labels: place them again (no new render needed)
  let labelsDirty = false;
  const onScroll = () => {
    labelsDirty = true;
  };
  window.addEventListener("scroll", onScroll, { passive: true });
  const stopLoop = onFrame(() => {
    if (insetEl && insetRect) {
      if (!insetEl.isConnected) insetEl = null;
      else {
        const r = elRect(insetEl);
        const d = Math.abs(r.x - insetRect.x) + Math.abs(r.y - insetRect.y) + Math.abs(r.w - insetRect.w) + Math.abs(r.h - insetRect.h);
        if (d > 0.25) {
          insetRect = r;
          applyCamera();
        }
      }
    }
    if (labelsDirty && !dirty && !disposed) {
      labelsDirty = false;
      placeLabels();
    }
    if (disposed || !dirty) return;
    // behind flat content the drift needs only every other frame (never in film mode)
    if (dimLevel > 0.5 && !film && ++frame % 2) return;
    dirty = false;
    if (dimLevel >= 0.999) return;
    renderer.render(scene, camera);
    placeLabels();
  });

  let liveFlag = true;

  /** Moves that act on the scene wait for the latest load to land first. */
  let pending: Promise<void> = Promise.resolve();
  let inflight = 0;
  /** Marks and lines asked for while a scene is loading land on that scene, not the old one. */
  function afterLoad(f: () => void) {
    if (inflight > 0) void pending.then(f);
    else f();
  }
  async function loadScene(ref: SceneRef): Promise<void> {
      const token = ++loadToken;
      const l = await get(ref);
      if (token !== loadToken || disposed) return;
      if (cur === l) return;
      stopPoses();
      gripperCancel?.();
      gripperCancel = null;
      clearMarks();
      markIds = [];
      lineSpecs = [];
      clearLines();
      const hadLens = lensCam;
      show(l);
      // start every scene from the scene file's own poses
      for (const o of l.objects.values()) setObjPose(o, null);
      gripperOffset.set(0, 0, 0);
      setGripper(gripperOffset);
      slideState = "measured";
      if (hadLens) {
        await lensTexture(hadLens);
        updateLensCard();
      }
      if (!camInit) {
        camInit = true;
        setCam(shotState("arrival"));
      }
  }

  const world: World = {
    get live() {
      return liveFlag;
    },
    get current() {
      return cur?.ref ?? null;
    },

    load(ref) {
      inflight++;
      const p = loadScene(ref).finally(() => {
        inflight--;
      });
      pending = p.catch(() => {});
      // a scene that will not load leaves the current one on stage; callers never see a throw
      return pending;
    },

    async shot(name, opts) {
      await pending;
      if (!cur) return;
      undim();
      void zoomTo(1, opts?.dur ?? DUR.camera);
      lastShot = name;
      // marks and lines set in the same moment are framed by this move
      if (name === "pullback") await null;
      const end = shotState(name, opts?.camera);
      const dur = opts?.dur ?? DUR.camera;
      if (name === "cameras") world.cameras(true);
      // leaving the robot's eye for another view: its picture gives way on the way out
      const eye = name.startsWith("eye_");
      const was = eye ? 0 : lensOpacity;
      await moveTo(end, dur, (k) => {
        if (was > 0) {
          lensOpacity = was * (1 - THREE.MathUtils.clamp(k / 0.5, 0, 1));
          updateLensCard();
        }
      });
      if (was > 0) {
        lensOpacity = 0;
        lensCam = null;
        updateLensCard();
      }
      if (name === "orbit") startOrbit();
      if (name === "pullback") await reframe();
    },

    async lens(open, opts) {
      await pending;
      if (!cur) return;
      undim();
      void zoomTo(1, opts?.dur ?? DUR.camera);
      const dur = opts?.dur ?? DUR.camera;
      if (!open) {
        lastShot = "eye";
        const camId = opts?.camera ?? lensCam ?? "front";
        await lensTexture(camId);
        const was = lensCam === camId ? lensOpacity : 0;
        lensCam = camId;
        const end = eyeState(camId);
        if (!end) return;
        const atEye = camState.pos.distanceTo(end.pos) < 1e-3;
        await moveTo(end, atEye ? Math.min(dur, DUR.move) : dur, (k) => {
          // the picture arrives as the camera settles into the robot's eye
          const f = atEye ? k : THREE.MathUtils.clamp((k - 0.6) / 0.4, 0, 1);
          lensOpacity = was + (1 - was) * f;
          updateLensCard();
        });
      } else {
        lastShot = "pullback";
        await null; // marks and lines set in the same moment are framed by this move
        const from = lensCam ?? opts?.camera ?? "front";
        lensCam = from;
        pullFrom = from;
        const was = lensOpacity;
        const end = shotState("pullback", from);
        await moveTo(end, dur, (k) => {
          // the picture gives way as the camera pulls back
          lensOpacity = was * (1 - THREE.MathUtils.clamp(k / 0.55, 0, 1));
          updateLensCard();
        });
        lensOpacity = 0;
        lensCam = null;
        updateLensCard();
        await reframe();
      }
    },

    mark(marks) {
      afterLoad(() => {
        mark(marks);
        wantReframe();
      });
    },

    measure(lines) {
      afterLoad(() => {
        lineSpecs = lines;
        drawLines(true);
        setCamsLit(camsLit);
        wantReframe();
      });
    },

    async travel(objectId, opts) {
      await pending;
      if (!cur) return;
      undim();
      const o = cur.objects.get(objectId);
      if (!o) return;
      scene.updateMatrixWorld(true);
      const b = objWorldBox(o);
      const c = b.getCenter(new THREE.Vector3());
      const goal = new THREE.Vector3(c.x, b.max.y + 0.035, c.z);
      const off = goal.sub(cur.tip);
      const had = lineSpecs.length > 0;
      if (had) clearLines();
      await moveGripper(off, opts?.dur ?? DUR.camera);
      if (had) drawLines(false);
    },

    async settle(opts) {
      await pending;
      if (!cur) return;
      undim();
      const l = cur;
      const pf = await poses("settle", l.ref.sceneId);
      if (!pf || cur !== l) return;
      const sampled: Record<string, Pose> = {};
      const settled: Record<string, Pose> = {};
      for (const [id, p] of Object.entries(pf.objects)) {
        if (p.sampled) sampled[id] = p.sampled;
        if (p.settled) settled[id] = p.settled;
      }
      // the objects arrive from just above where they were placed, then settle where physics left
      // them (both poses from the run's files; the arrival lift is the only illustration)
      const arrive: Record<string, Pose> = {};
      for (const [id, p] of Object.entries(sampled))
        arrive[id] = { position: [p.position[0], p.position[1], p.position[2] + 0.2], rotation: p.rotation };
      const [a, b] = opts?.reverse ? [settled, sampled] : [arrive, settled];
      clearMarks();
      clearLines();
      for (const [id, p] of Object.entries(a)) {
        const o = cur.objects.get(id);
        if (o) setObjPose(o, p);
      }
      invalidate();
      await animatePoses(a, b, opts?.dur ?? DUR.camera * 1.3, { stagger: 0.35, fall: !opts?.reverse });
    },

    cameras(on) {
      camsCancel?.();
      const from = camsLit;
      const to = on ? 1 : 0;
      camsCancel = tween({ dur: DUR.move, onUpdate: (k) => setCamsLit(from + (to - from) * k) });
    },

    async slide(opts) {
      await pending;
      if (!cur) return;
      undim();
      const l = cur;
      const pf = await poses("slide", l.ref.sceneId);
      if (!pf || cur !== l) return;
      const to = opts?.to ?? "measured";
      const other = to === "measured" ? "planned" : "measured";
      const a: Record<string, Pose> = {};
      const b: Record<string, Pose> = {};
      for (const [id, p] of Object.entries(pf.objects)) {
        if (p[other]) a[id] = p[other];
        if (p[to]) b[id] = p[to];
      }
      if (slideState === to) {
        // play it from the other end so the move is always seen
        for (const [id, p] of Object.entries(a)) {
          const o = cur.objects.get(id);
          if (o) setObjPose(o, p);
        }
      }
      const from = slideState === to ? a : currentPoses();
      slideState = to;
      clearLines();
      await animatePoses(from, b, opts?.dur ?? DUR.camera * 1.2, { stagger: 0.25 });
      if (lineSpecs.length) drawLines(false);
    },

    clear() {
      clearMarks();
      markIds = [];
      lineSpecs = [];
      clearLines();
      invalidate();
    },

    async dim(level, opts) {
      await dimTo(level, opts?.dur ?? DUR.move);
    },

    async turn(deg = 40, opts) {
      await pending;
      // a move already under way (the pull-back) finishes first; the turn follows it
      if (camCancel.fn && camDone) await camDone;
      if (!cur) return;
      undim();
      lastShot = "turn";
      const tgt = camState.target.clone();
      const s = sph(camState.pos, tgt);
      // turn away from the robot's own eye, so the turn always reveals something new
      const away = angDelta(frontAz(), sph(camState.pos, pivot()).az);
      const rad = THREE.MathUtils.degToRad(deg) * (away > 0.05 ? 1 : -1);
      const was = lensOpacity;
      const sh = camState.shift;
      const endPos = fromSph(tgt, s.r * 1.08, s.az + rad, Math.min(1.3, s.el + 0.12));
      const end: CamState = { pos: endPos, target: tgt, quat: lookQuat(endPos, tgt), fov: camState.fov, shift: sh };
      // the turn arcs about the scene's centre, not the table's, so the subject stays put
      stopCamera();
      const start = { pos: camState.pos.clone(), quat: camState.quat.clone(), fov: camState.fov };
      const d0 = lookQuat(start.pos, tgt).invert().multiply(start.quat);
      await new Promise<void>((resolve) => {
        camCancel.resolve = resolve;
        let fin = false;
        const stop = tween({
          dur: opts?.dur ?? DUR.camera,
          onUpdate: (k) => {
            const pos = fromSph(tgt, s.r * (1 + 0.08 * k), s.az + rad * k, s.el + (Math.min(1.3, s.el + 0.12) - s.el) * k);
            const q = lookQuat(pos, tgt).multiply(d0.clone().slerp(new THREE.Quaternion(), k));
            setCam({ pos, target: tgt, quat: q, fov: start.fov, shift: sh });
            if (was > 0) {
              lensOpacity = was * (1 - THREE.MathUtils.clamp(k / 0.5, 0, 1));
              updateLensCard();
            }
          },
          onDone: () => {
            fin = true;
            camCancel.fn = null;
            camCancel.resolve = null;
            setCam(end);
            resolve();
          },
        });
        if (!fin) camCancel.fn = stop;
      });
      if (was > 0) {
        lensOpacity = 0;
        lensCam = null;
        updateLensCard();
      }
    },

    async home(opts) {
      if (!cur) return;
      const dur = opts?.dur ?? DUR.quick;
      const ref = refPoses();
      const moved = gripperOffset.lengthSq() > 1e-8;
      const jobs: Promise<void>[] = [];
      // a settle or slide already playing is the chapter's own picture: leave it
      if (!poseCancel) jobs.push(animatePoses(currentPoses(), ref, dur));
      if (moved && !gripperCancel) jobs.push(moveGripper(new THREE.Vector3(), dur));
      slideState = "measured";
      await Promise.all(jobs);
    },

    inset(target, opts) {
      // the framing moves to the new area on the clock, never a cut; an element is followed
      // every frame after that (so a picture in a panel stays lined up while the page scrolls)
      if (!target && !insetRect && !insetCancel) return;
      insetCancel?.();
      insetEl = null;
      const { w, h } = size();
      const full = { x: 0, y: 0, w, h };
      const el = target instanceof HTMLElement ? target : null;
      const goal = () => (el ? elRect(el) : ((target as InsetRect | null) ?? full));
      const a = insetRect ?? full;
      let fin = false;
      const stop = tween({
        dur: opts?.dur ?? DUR.move,
        onUpdate: (k) => {
          const b = goal();
          insetRect =
            k >= 1 && !target
              ? null
              : { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, w: a.w + (b.w - a.w) * k, h: a.h + (b.h - a.h) * k };
          applyCamera();
        },
        onDone: () => {
          fin = true;
          insetCancel = null;
          insetEl = el;
        },
      });
      if (!fin) insetCancel = stop;
    },

    async zoom(factor = 1, opts) {
      await zoomTo(Math.max(0.5, Math.min(4, factor)), opts?.dur ?? DUR.move);
    },

    lastUse() {
      return lastUse;
    },

    drift() {
      // a slow orbit from wherever the camera is, without a move to start it
      if (orbitStop || camCancel.fn) return;
      // the robot's eye is held: it must keep lining up with its picture
      if (lastShot === "eye" || lastShot?.startsWith("eye_")) return;
      lastShot = "orbit";
      if (lensOpacity > 0) {
        const was = lensOpacity;
        tween({
          dur: DUR.move,
          onUpdate: (k) => {
            lensOpacity = was * (1 - k);
            if (k >= 1) lensCam = null;
            updateLensCard();
            invalidate();
          },
        });
      }
      startOrbit();
    },

    setFilm(on) {
      film = on;
      resize();
    },

    onDrag(f) {
      dragCb = f;
    },

    onLost(f) {
      lostCb = f;
    },

    dispose() {
      disposed = true;
      stopLoop();
      stopCamera();
      ro.disconnect();
      window.removeEventListener("pointerdown", onDown);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      labels.replaceChildren();
      envTex.dispose();
      pmrem.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
    },
  };

  let camInit = false;
  let dimCancel: { stop: () => void; resolve: () => void } | null = null;
  function dimTo(level: number, dur: number): Promise<void> {
    if (dimCancel) {
      dimCancel.stop();
      dimCancel.resolve();
      dimCancel = null;
    }
    const from = dimLevel;
    const to = THREE.MathUtils.clamp(level, 0, 1);
    if (Math.abs(to - from) < 1e-3) return Promise.resolve();
    return new Promise<void>((resolve) => {
      let done = false;
      const stop = tween({
        dur,
        onUpdate: (k) => {
          dimLevel = from + (to - from) * k;
          veil.style.opacity = String(dimLevel);
          labels.style.opacity = String(1 - dimLevel);
          updateLensCard();
          invalidate();
        },
        onDone: () => {
          done = true;
          dimCancel = null;
          resolve();
        },
      });
      if (!done) dimCancel = { stop, resolve };
    });
  }
  /** Anything that moves on the stage brings it back to full light. */
  function undim() {
    lastUse = now();
    if (dimLevel > 1e-3 || dimCancel) void dimTo(0, DUR.move);
  }
  let lastUse = -Infinity;
  let insetCancel: (() => void) | null = null;
  let zoomCancel: (() => void) | null = null;
  function zoomTo(k: number, dur: number): Promise<void> {
    zoomCancel?.();
    const from = zoomK;
    if (Math.abs(from - k) < 1e-4) return Promise.resolve();
    return new Promise((resolve) => {
      let fin = false;
      const stop = tween({
        dur,
        onUpdate: (x) => {
          zoomK = from + (k - from) * x;
          applyCamera();
        },
        onDone: () => {
          fin = true;
          zoomCancel = null;
          resolve();
        },
      });
      if (!fin) zoomCancel = stop;
    });
  }
  let insetEl: HTMLElement | null = null;
  type InsetRect = { x: number; y: number; w: number; h: number };
  function elRect(el: HTMLElement): InsetRect {
    const r = el.getBoundingClientRect();
    return { x: r.left, y: r.top, w: r.width, h: r.height };
  }
  let lastShot: string | null = null;
  let pullFrom: Camera = "front";
  let reframePending = false;
  /** Marks or lines arrived after a pull-back: frame them, in one short calm move. */
  function wantReframe() {
    if (lastShot !== "pullback") return;
    reframePending = true;
    if (!camCancel.fn) void reframe();
  }
  async function reframe() {
    if (!reframePending || lastShot !== "pullback") return;
    reframePending = false;
    const end = shotState("pullback", pullFrom);
    if (end.pos.distanceTo(camState.pos) < 0.01) return;
    await moveTo(end, DUR.move);
  }
  resize();
  setCam(camState);
  return world;
}
