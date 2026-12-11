"use client";
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

type Vec = [number, number, number];

export default function Viewer({ lattice, positions }: { lattice: Vec[]; positions: Vec[] }) {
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
    const atoms = positions.map(point => {
      const atom = new THREE.Mesh(sphere, material);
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
  return <div className="viewer-shell" ref={shell}><div ref={host} className="viewer" hidden={fallback} role="img" aria-label="Interactive three-dimensional unit cell" />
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
  </div>;
}
