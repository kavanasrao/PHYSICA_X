"use client";
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

type Vec = [number, number, number];

export default function Viewer({ lattice, positions, species }: { lattice: Vec[]; positions: Vec[]; species: string[] }) {
  const [picked, setPicked] = useState<number[]>([]);
  const [precision,setPrecision] = useState(5);
  const tip = useRef<HTMLDivElement>(null);
  const ray = useRef<(event: PointerEvent) => THREE.Object3D | undefined>(() => undefined);
  const inverse = new THREE.Matrix3().set(...lattice[0], ...lattice[1], ...lattice[2]).transpose().invert();
  function describe(i: number) {
    const fractional = new THREE.Vector3(...positions[i]).applyMatrix3(inverse).toArray();
    const format = (v: number[]) => v.map(x => x.toFixed(precision)).join(", ");
    return `${species[i]} ? site ${i+1} ? xyz (${format(positions[i])}) ? ? fractional (${format(fractional)}) ? cell [0,0,0]`;
  }
  function select(i: number) {
    setPicked(previous => previous.includes(i) ? previous.filter(n => n !== i) : [...previous.slice(-3),i]);
  }
  const points = picked.filter(i => positions[i]).map(i => new THREE.Vector3(...positions[i]));
  let measurement = "";
  if (points.length === 2) measurement = "Direct distance " + points[0].distanceTo(points[1]).toFixed(precision) + " ?";
  if (points.length >= 3) {
    const u = points[0].clone().sub(points[1]), v = points[2].clone().sub(points[1]);
    if (points.length === 3 && u.lengthSq() && v.lengthSq()) measurement = "Angle " + THREE.MathUtils.radToDeg(u.angleTo(v)).toFixed(precision) + "?";
    if (points.length === 4) {
      const n = u.clone().negate().cross(v), m = v.clone().cross(points[3].clone().sub(points[2]));
      measurement = n.lengthSq() && m.lengthSq() ? "Dihedral " + THREE.MathUtils.radToDeg(Math.atan2(n.clone().cross(m).dot(v.normalize()), n.dot(m))).toFixed(precision) + "?" : "Undefined dihedral (collinear sites)";
    }
  }
  const shell = useRef<HTMLDivElement>(null);
  const host = useRef<HTMLDivElement>(null);
  const model = useRef<THREE.Group | null>(null);
  const draw = useRef<() => void>(() => {});
  const reset = useRef<() => void>(() => {});
  const palette = useRef<() => void>(() => {});
  const fit = useRef<(radius: number) => void>(() => {});
  const zoom = useRef<(factor: number) => void>(() => {});
  const boundary = useRef<THREE.LineSegments | null>(null);
  const [cellVisible, setCellVisible] = useState(true);
  const [viewError, setViewError] = useState("");
  const [fallback, setFallback] = useState(false);
  useEffect(() => {
    const target = host.current!;
    let renderer: THREE.WebGLRenderer;
    try { renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true }); }
    catch { setFallback(true); return; }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    target.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(36, 1, .01, 100);
    camera.position.set(2.4, 1.8, 2.8);
    const controls = new OrbitControls(camera, renderer.domElement);
    const caster = new THREE.Raycaster();
    ray.current = event => {
      const box = renderer.domElement.getBoundingClientRect();
      caster.setFromCamera(new THREE.Vector2(2*(event.clientX-box.left)/box.width-1,1-2*(event.clientY-box.top)/box.height), camera);
      return caster.intersectObjects(model.current?.children.filter(obj => obj instanceof THREE.Mesh) ?? [],false)[0]?.object;
    };
    let radius = 1;
    function resetCamera() {
      const vertical = THREE.MathUtils.degToRad(camera.fov / 2);
      const horizontal = Math.atan(Math.tan(vertical) * camera.aspect);
      const distance = radius * 1.12 / Math.sin(Math.min(vertical, horizontal));
      controls.minDistance = radius * 1.15;
      controls.maxDistance = distance * 4;
      camera.position.set(2.4, 1.8, 2.8).setLength(distance);
      controls.target.set(0,0,0);
      camera.near = Math.max(.001, radius / 100);
      camera.far = distance * 6;
      camera.updateProjectionMatrix();
      controls.update();
      draw.current();
    }
    fit.current = value => { radius = value; resetCamera(); };
    reset.current = resetCamera;
    zoom.current = factor => {
      const offset = camera.position.clone().sub(controls.target);
      offset.setLength(THREE.MathUtils.clamp(offset.length() * factor, controls.minDistance, controls.maxDistance));
      camera.position.copy(controls.target).add(offset);
      controls.update();
    };
    model.current = new THREE.Group();
    scene.add(model.current, new THREE.HemisphereLight(0xffffff, 0x727c70, 2));
    const light = new THREE.DirectionalLight(0xffffff, 2);
    light.position.set(4,5,3); scene.add(light);
    draw.current = () => renderer.render(scene, camera);
    const resize = new ResizeObserver(() => {
      if (!target.clientWidth || !target.clientHeight) return;
      camera.aspect = target.clientWidth / target.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(target.clientWidth, target.clientHeight, false);
      resetCamera();
    });
    resize.observe(target);
    controls.addEventListener("change", draw.current);
    palette.current = () => {
      const css = getComputedStyle(target);
      model.current?.children.forEach(item => {
        if (item instanceof THREE.LineSegments || item instanceof THREE.Mesh)
          item.material.color.set(css.getPropertyValue(item.userData.color ?? (item instanceof THREE.Mesh ? "--atom" : "--accent")).trim());
      });
      draw.current();
    };
    const observer = new MutationObserver(palette.current);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    const media = matchMedia("(prefers-color-scheme: light)");
    media.addEventListener("change", palette.current);
    return () => {
      media.removeEventListener("change", palette.current);
      observer.disconnect(); resize.disconnect(); controls.dispose();
      renderer.dispose(); renderer.domElement.remove(); model.current = null;
    };
  }, []);
  useEffect(() => {
    const group = model.current;
    if (!group) return;
    const basis = lattice.map(v => new THREE.Vector3(...v));
    const cellVertices = Array.from({length:8}, (_, i) =>
      basis.reduce((v, b, j) => i & (1 << j) ? v.add(b) : v, new THREE.Vector3()));
    const bounds = new THREE.Box3().setFromPoints([...cellVertices, ...positions.map(point => new THREE.Vector3(...point))]);
    const center = bounds.getCenter(new THREE.Vector3());
    const scale = 1 / Math.max(...basis.map(v => v.length()));
    const vertices = cellVertices.map(point => point.sub(center).multiplyScalar(scale));
    const edges = vertices.flatMap((v, i) => basis.flatMap((_, j) => i & (1 << j) ? [] : [v, vertices[i | (1 << j)]]));
    const lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(edges), new THREE.LineBasicMaterial());
    const sphere = new THREE.SphereGeometry(.047, 16, 12);
    const material = new THREE.MeshStandardMaterial({ roughness: .4 });
    const atoms = positions.map((point,i) => {
      const atom = new THREE.Mesh(sphere, material);
      atom.userData.index = i;
      atom.position.copy(new THREE.Vector3(...point).sub(center).multiplyScalar(scale));
      return atom;
    });
    const axes = [1, 2, 4].map((index, axis) => {
      const geometry = new THREE.BufferGeometry().setFromPoints([vertices[0], vertices[index]]);
      const line = new THREE.LineSegments(geometry, new THREE.LineBasicMaterial());
      line.userData.color = ["--axis-a", "--axis-b", "--axis-c"][axis];
      return line;
    });
    boundary.current = lines;
    group.add(lines, ...atoms, ...axes);
    fit.current(Math.max(...vertices.map(v => v.length()), ...atoms.map(atom => atom.position.length())) + .06);
    palette.current();
    return () => {
      group.remove(lines, ...atoms, ...axes);
      for (const axis of axes) { axis.geometry.dispose(); axis.material.dispose(); }
      boundary.current = null;
      lines.geometry.dispose(); lines.material.dispose(); sphere.dispose(); material.dispose();
    };
  }, [lattice, positions]);
  useEffect(() => {
    if (boundary.current) boundary.current.visible = cellVisible;
    draw.current();
  }, [cellVisible, lattice, positions]);
  return <div className="viewer-shell" ref={shell} onKeyDown={e => { if(e.key === "Escape") setPicked([]); }}>
    <div ref={tip} role="tooltip" hidden style={{position:"fixed",pointerEvents:"none",zIndex:50,maxWidth:"min(280px,90vw)",padding:8,background:"var(--surface)",color:"var(--text)",fontFamily:"monospace"}}/>
    <div onPointerMove={e => {
      const box = tip.current!, hit = ray.current(e.nativeEvent);
      box.hidden = !hit || !!e.buttons;
      if (!box.hidden && hit) {
        box.textContent = describe(hit.userData.index);
        box.style.left = Math.max(0, Math.min(innerWidth-box.offsetWidth,e.clientX+14))+"px";
        box.style.top = Math.max(0, Math.min(innerHeight-box.offsetHeight,e.clientY+14))+"px";
      }
    }} onPointerLeave={() => {if(tip.current) tip.current.hidden=true;}} onClick={e => {
      const hit=ray.current(e.nativeEvent as PointerEvent); if(hit) select(hit.userData.index);
    }} ref={host} className="viewer" hidden={fallback} role="img" aria-label="Interactive three-dimensional unit cell" />
    {fallback ? <p>WebGL is unavailable. Cartesian coordinates are listed below.</p> : <>
      <div className="viewer-tools">
        <button type="button" onClick={() => zoom.current(.8)}>Zoom in</button>
        <button type="button" onClick={() => zoom.current(1.25)}>Zoom out</button>
        <button type="button" onClick={() => reset.current()}>Reset cell view</button>
        <button type="button" aria-pressed={cellVisible} onClick={() => setCellVisible(!cellVisible)}>Cell boundary</button>
        <button type="button" onClick={async () => {
          try {
            setViewError("");
            if (document.fullscreenElement) await document.exitFullscreen();
            else await shell.current?.requestFullscreen();
          } catch { setViewError("Fullscreen is unavailable in this browser context."); }
        }}>Toggle fullscreen</button>
      </div>
      <p className="viewer-caption"><span className="axis-a">a</span> &middot; <span className="axis-b">b</span> &middot; <span className="axis-c">c</span> lattice vectors &middot; Spheres show atomic sites</p>
      {viewError && <p className="error" role="status">{viewError}</p>}
    </>}
    <details><summary>Atomic site inspector</summary>
      <label>Decimal places <select value={precision} onChange={e => setPrecision(Number(e.target.value))}>{[2,3,4,5,6].map(n => <option key={n}>{n}</option>)}</select></label>
      <p>Select two to four sites in measurement order. Measurements use direct Cartesian coordinates.</p>
      {positions.map((_,i) => <button key={i} aria-pressed={picked.includes(i)} onClick={() => select(i)}>{species[i]} {i+1}</button>)}
    </details>
    {picked.length > 0 && <aside aria-live="polite">{picked.filter(i => positions[i]).map(i => <p key={i}><code>{describe(i)}</code></p>)}<strong>{measurement}</strong> <button onClick={() => setPicked([])}>Clear selection</button></aside>}
  </div>;
}
