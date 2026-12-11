"use client";
import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

type Vec = [number, number, number];

export default function Viewer({ lattice, positions }: { lattice: Vec[]; positions: Vec[] }) {
  const host = useRef<HTMLDivElement>(null);
  const model = useRef<THREE.Group | null>(null);
  const draw = useRef<() => void>(() => {});
  const reset = useRef<() => void>(() => {});
  const palette = useRef<() => void>(() => {});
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
    controls.minDistance = 1.2; controls.maxDistance = 8;
    controls.saveState();
    reset.current = () => controls.reset();
    model.current = new THREE.Group();
    scene.add(model.current, new THREE.HemisphereLight(0xffffff, 0x727c70, 2));
    const light = new THREE.DirectionalLight(0xffffff, 2);
    light.position.set(4,5,3); scene.add(light);
    draw.current = () => renderer.render(scene, camera);
    const resize = new ResizeObserver(() => {
      camera.aspect = target.clientWidth / Math.max(target.clientHeight, 1);
      camera.updateProjectionMatrix();
      renderer.setSize(target.clientWidth, target.clientHeight, false);
      draw.current();
    });
    resize.observe(target);
    controls.addEventListener("change", draw.current);
    palette.current = () => {
      const css = getComputedStyle(target);
      model.current?.children.forEach(item => {
        if (item instanceof THREE.LineSegments || item instanceof THREE.Mesh)
          item.material.color.set(css.getPropertyValue(item instanceof THREE.Mesh ? "--atom" : "--accent").trim());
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
    const center = basis.reduce((sum, v) => sum.add(v), new THREE.Vector3()).multiplyScalar(.5);
    const scale = 1 / Math.max(...basis.map(v => v.length()));
    const vertices = Array.from({ length: 8 }, (_, i) =>
      basis.reduce((v, b, j) => i & (1 << j) ? v.add(b) : v, new THREE.Vector3())
        .sub(center).multiplyScalar(scale));
    const edges = vertices.flatMap((v, i) => basis.flatMap((_, j) => i & (1 << j) ? [] : [v, vertices[i | (1 << j)]]));
    const lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(edges), new THREE.LineBasicMaterial());
    const sphere = new THREE.SphereGeometry(.047, 16, 12);
    const material = new THREE.MeshStandardMaterial({ roughness: .4 });
    const atoms = positions.map(point => {
      const atom = new THREE.Mesh(sphere, material);
      atom.position.copy(new THREE.Vector3(...point).sub(center).multiplyScalar(scale));
      return atom;
    });
    group.add(lines, ...atoms);
    palette.current();
    return () => {
      group.remove(lines, ...atoms);
      lines.geometry.dispose(); lines.material.dispose(); sphere.dispose(); material.dispose();
    };
  }, [lattice, positions]);
  return <><div ref={host} className="viewer" hidden={fallback} role="img" aria-label="Interactive three-dimensional unit cell" />
    {fallback ? <p>WebGL is unavailable. Cartesian coordinates are listed below.</p> : <button onClick={() => reset.current()}>Reset cell view</button>}</>;
}
