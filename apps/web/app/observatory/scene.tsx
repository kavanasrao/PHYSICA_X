"use client";

import { useEffect, useRef } from "react";
import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

type Props = {
  selected: number;
  paused: boolean;
  reset: number;
  onReady: (ready: boolean) => void;
  onSelect: (index: number) => void;
};

type Palette = {
  line: T.LineBasicMaterial;
  gold: T.LineBasicMaterial;
  atom: T.MeshStandardMaterial;
  face: T.MeshStandardMaterial;
};

function cage(geometry: T.BufferGeometry, palette: Palette) {
  const group = new T.Group();
  group.add(new T.Mesh(geometry, palette.face), new T.LineSegments(new T.EdgesGeometry(geometry, 14), palette.line));
  return group;
}

function ring(radius: number, tilt: number, yaw: number, material: T.LineBasicMaterial) {
  const points = Array.from({length: 80}, (_, i) => {
    const a = i * Math.PI / 40;
    return new T.Vector3(radius * Math.cos(a), radius * Math.sin(a), 0);
  });
  const orbit = new T.LineLoop(new T.BufferGeometry().setFromPoints(points), material);
  orbit.rotation.set(tilt, yaw, 0);
  return orbit;
}

function geometry(p: Palette) {
  const core = cage(new T.IcosahedronGeometry(.59), p);
  core.add(ring(1.45, .66, .45, p.gold), ring(1.32, -.64, .78, p.line), ring(1.35, 0, 1.35, p.gold));
  const bead = new T.SphereGeometry(.095, 12, 8);
  const atom = (x: number, y: number, z: number) => {
    const mesh = new T.Mesh(bead, p.atom);
    mesh.position.set(x, y, z);
    return mesh;
  };

  const crystal = cage(new T.BoxGeometry(1.3, 1.3, 1.3), p);
  const diamondSites = [[0,0,0],[0,.5,.5],[.5,0,.5],[.5,.5,0]];
  for (const position of diamondSites.flatMap(site => [site, site.map(value => value + .25)])) {
    crystal.add(atom(...position.map(value => 1.3 * (value - .5)) as [number,number,number]));
  }

  const quantum = new T.Group();
  const sphere = new T.SphereGeometry(.72, 16, 10);
  quantum.add(new T.Mesh(sphere, p.face), new T.LineSegments(new T.WireframeGeometry(sphere), p.line),
    ring(.88, .92, .45, p.gold), new T.ArrowHelper(new T.Vector3(.52,.68,.52).normalize(), new T.Vector3(), .82, p.gold.color));

  const spectra = new T.Group();
  for (let j = 0; j < 5; j++) {
    const points = Array.from({length: 82}, (_, i) => {
      const x = (i - 40.5) / 43;
      return new T.Vector3(x, (.34 * Math.sin(7*x) + .14 * Math.sin(14*x + j*.65)), (j - 2) * .22);
    });
    spectra.add(new T.Line(new T.BufferGeometry().setFromPoints(points), j === 2 ? p.gold : p.line));
  }

  const metrology = cage(new T.BoxGeometry(1.16, .045, .78), p);
  const rays = [
    new T.Vector3(-.88,.84,0), new T.Vector3(), new T.Vector3(.88,.84,0),
    new T.Vector3(-.65,.84,.22), new T.Vector3(.19,0,.22), new T.Vector3(1.03,.84,.22),
  ];
  for (let i = 0; i < rays.length; i += 3)
    metrology.add(new T.Line(new T.BufferGeometry().setFromPoints(rays.slice(i, i+3)), p.gold));

  const defect = cage(new T.BoxGeometry(1.12, 1.12, 1.12), p);
  for (const x of [-.56,0,.56]) for (const y of [-.56,0,.56]) for (const z of [-.56,0,.56]) {
    if (x !== 0 || y !== 0 || z !== 0) defect.add(atom(x,y,z));
  }

  const dimension = cage(new T.BoxGeometry(1.22,1.22,1.22), p);
  dimension.add(cage(new T.BoxGeometry(.63,.63,.63), p));
  const joins = [];
  for (const x of [-1,1]) for (const y of [-1,1]) for (const z of [-1,1])
    joins.push(new T.Vector3(x*.315,y*.315,z*.315), new T.Vector3(x*.61,y*.61,z*.61));
  dimension.add(new T.LineSegments(new T.BufferGeometry().setFromPoints(joins), p.gold));

  const inference = new T.Group();
  const nodes = [[-.74,.55,.15],[-.64,-.56,-.28],[0,.17,.48],[.69,.5,-.19],[.71,-.58,.15]] as const;
  nodes.forEach(([x,y,z]) => inference.add(atom(x,y,z)));
  const links = [[0,2],[1,2],[2,3],[2,4],[1,4]];
  inference.add(new T.LineSegments(new T.BufferGeometry().setFromPoints(
    links.flatMap(pair => pair.map(i => new T.Vector3(...nodes[i])))), p.line));

  const knowledge = new T.Group();
  for (let i = 0; i < 3; i++) {
    const grid = new T.GridHelper(1.35, 4);
    grid.material.dispose();
    grid.material = p.line;
    if (i === 1) grid.rotation.x = Math.PI / 2;
    if (i === 2) grid.rotation.z = Math.PI / 2;
    knowledge.add(grid);
  }
  knowledge.add(atom(0,0,0));
  return [core, crystal, quantum, spectra, metrology, defect, dimension, inference, knowledge];
}

export default function Scene(props: Props) {
  const host = useRef<HTMLDivElement>(null);
  const settings = useRef(props);
  const invalidate = useRef<() => void>(() => {});
  useEffect(() => { settings.current = props; invalidate.current(); }, [props]);

  useEffect(() => {
    const panel = host.current!;
    let renderer: T.WebGLRenderer;
    try { renderer = new T.WebGLRenderer({ alpha: true, antialias: true }); }
    catch { return; }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
    panel.appendChild(renderer.domElement);
    const scene = new T.Scene();
    scene.add(new T.HemisphereLight(0xfff9df, 0x6c817b, 2.25));
    const light = new T.DirectionalLight(0xfff5e9, 2);
    light.position.set(2, 5, 6);
    scene.add(light);
    const camera = new T.OrthographicCamera(-8,8,4,-4,.1,50);
    camera.position.set(0, 1.4, 13);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enablePan = false; controls.minZoom = .75; controls.maxZoom = 1.7;
    controls.saveState();
    const palette: Palette = {
      line: new T.LineBasicMaterial({transparent: true, opacity: .84}),
      gold: new T.LineBasicMaterial({transparent: true, opacity: .87}),
      atom: new T.MeshStandardMaterial({roughness: .29}),
      face: new T.MeshStandardMaterial({transparent: true, opacity: .19, roughness: .56, side: T.DoubleSide, depthWrite:false}),
    };
    const objects = geometry(palette);
    objects.forEach(object => scene.add(object));
    const ray = new T.Raycaster();
    ray.params.Line = { threshold: .13 };
    const hitVolumes = objects.map((object, i) => {
      const volume = new T.Mesh(new T.SphereGeometry(i === 0 ? 1.25 : 1.03, 12, 8), new T.MeshBasicMaterial({visible:false}));
      object.add(volume);
      return volume;
    });
    const axes = new T.Vector2();
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const theme = matchMedia("(prefers-color-scheme: light)");
    let frame = 0, phase = 0, last = 0, previousReset = settings.current.reset;
    let visible = true, active = true, compact = false;
    let press: [number, number] | undefined;

    function render(time: number) {
      frame = 0;
      const current = settings.current;
      const moving = visible && active && !current.paused && !motion.matches && !document.hidden;
      if (moving && last) phase += Math.min(time - last, 40) * .00011;
      last = moving ? time : 0;
      if (current.reset !== previousReset) {
        previousReset = current.reset;
        controls.reset();
        phase = 0;
      }
      objects.forEach((object, i) => {
        if (i > 0) {
          const a = (i - 1) * Math.PI / 4 + phase - .18;
          object.position.set((compact ? 2.7 : 5.45) * Math.cos(a), (compact ? 2.85 : 2.48) * Math.sin(a), .38 * Math.sin(a * 2));
          object.rotation.set(.38 + .19 * Math.sin(a), .39 + a * .43, -.13 * Math.cos(a));
        } else {
          object.rotation.set(.1, phase * .65, .12);
        }
        object.scale.setScalar(current.selected === i && i !== 0 ? 1.19 : compact && i > 0 ? .8 : 1);
      });
      renderer.render(scene, camera);
      if (moving) schedule();
    }

    function schedule() {
      if (!frame && active && visible) frame = requestAnimationFrame(render);
    }
    invalidate.current = schedule;
    function recolor() {
      const style = getComputedStyle(panel);
      palette.line.color.set(style.getPropertyValue("--accent").trim());
      palette.gold.color.set(style.getPropertyValue("--gold").trim());
      palette.atom.color.set(style.getPropertyValue("--atom").trim());
      palette.face.color.copy(palette.line.color);
      schedule();
    }
    function resize() {
      const width = panel.clientWidth, height = panel.clientHeight;
      if (!width || !height) return;
      compact = width / height < 1.4;
      const halfWidth = compact ? 4.15 : 7.05;
      const halfHeight = Math.max(3.6, halfWidth * height / width);
      const viewWidth = halfHeight * width / height;
      camera.left = -viewWidth; camera.right = viewWidth;
      camera.top = halfHeight; camera.bottom = -halfHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height, false);
      schedule();
    }
    function pointerDown(event: PointerEvent) {
      if (event.isPrimary && event.button === 0) press = [event.clientX, event.clientY];
    }
    function pointerUp(event: PointerEvent) {
      const start = press;
      press = undefined;
      if (!event.isPrimary || !start || Math.hypot(event.clientX - start[0], event.clientY - start[1]) > 6) return;
      const rect = renderer.domElement.getBoundingClientRect();
      axes.set((event.clientX-rect.left)/rect.width*2-1, 1-(event.clientY-rect.top)/rect.height*2);
      ray.setFromCamera(axes,camera);
      const hit = ray.intersectObjects(hitVolumes, false)[0];
      if (hit) settings.current.onSelect(hitVolumes.findIndex(volume => volume === hit.object));
    }
    function cancelPress() { press = undefined; }
    function lost(event: Event) {
      event.preventDefault();
      active = false;
      settings.current.onReady(false);
    }
    function restored() {
      active = true;
      settings.current.onReady(true);
      schedule();
    }
    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(panel);
    const themeObserver = new MutationObserver(recolor);
    themeObserver.observe(document.documentElement, {attributes: true, attributeFilter:["data-theme"]});
    const intersection = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      last = 0;
      schedule();
    });
    intersection.observe(panel);
    controls.addEventListener("change", schedule);
    document.addEventListener("visibilitychange", schedule);
    theme.addEventListener("change", recolor);
    motion.addEventListener("change", schedule);
    renderer.domElement.addEventListener("pointerdown", pointerDown);
    renderer.domElement.addEventListener("pointerup", pointerUp);
    renderer.domElement.addEventListener("pointercancel", cancelPress);
    renderer.domElement.addEventListener("webglcontextlost", lost);
    renderer.domElement.addEventListener("webglcontextrestored", restored);
    recolor(); resize();
    settings.current.onReady(true);
    return () => {
      invalidate.current = () => {};
      cancelAnimationFrame(frame);
      resizeObserver.disconnect(); themeObserver.disconnect(); intersection.disconnect();
      document.removeEventListener("visibilitychange", schedule);
      theme.removeEventListener("change", recolor);
      motion.removeEventListener("change", schedule);
      controls.dispose();
      const geometries = new Set<T.BufferGeometry>();
      const materials = new Set<T.Material>();
      scene.traverse(node => {
        if (node instanceof T.Mesh || node instanceof T.Line) {
          geometries.add(node.geometry);
          for (const material of [node.material].flat()) materials.add(material);
        }
      });
      geometries.forEach(item => item.dispose());
      materials.forEach(item => item.dispose());
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  return <div className="orbit-canvas" ref={host} aria-hidden="true" />;
}
