"use client";
import { useEffect, useState } from "react";
import Navigation from "../navigation";
import { api } from "../client";

type Spec = { specimen_id: string; material: string; strain_percent: number; strain_uncertainty_percent: number; temperature_K: number; magnetic_field_T: number };
type Stale = { model: string; implemented: boolean; changed: string[] };
type Resolved = { composition: Record<string, number>; structure: string; provenance: string; lattice_parameters: Record<string, number>; volume_A3: number; volume_uncertainty_A3: number; notes: string[] };
type Sweep = { strain_percent: number[]; two_theta_deg: number[]; sensitivity_deg_per_unit_strain: number[]; d0_A: number };
type MC = { mean_deg: number; std_deg: number; linearised_std_deg: number; nominal_deg: number; percentile_2p5_deg: number; percentile_97p5_deg: number; n: number; seed: number };

const PROPERTIES = ["Lattice parameter", "Peak position", "Strain", "Crystallite size", "Defect density"];
const LABS = ["crystal", "metrology", "spectra", "defect", "quantum", "inference"];
const KEY = "physica-x/research/v1";
const row = { display: "flex", alignItems: "center", gap: 8 } as const;
const box = { width: 16, height: 16, minWidth: 16, padding: 0 } as const;

export default function Research() {
  const [question, setQuestion] = useState("How far does a 1% isotropic tensile strain shift the Si (111) reflection?");
  const [spec, setSpec] = useState<Spec>({ specimen_id: "SPEC-001", material: "Si", strain_percent: 1, strain_uncertainty_percent: 0.05, temperature_K: 295, magnetic_field_T: 0 });
  const [props, setProps] = useState<string[]>(["Lattice parameter", "Peak position"]);
  const [labs, setLabs] = useState<string[]>(["crystal", "metrology"]);
  const [resolved, setResolved] = useState<{ spec: Spec; data: Resolved } | null>(null);
  const [stale, setStale] = useState<Stale[]>([]);
  const [sweep, setSweep] = useState<Sweep | null>(null);
  const [mc, setMc] = useState<MC | null>(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [log, setLog] = useState<string[]>([]);

  useEffect(() => { try { const s = JSON.parse(localStorage.getItem(KEY) ?? "null"); if (s) { setQuestion(s.question); setSpec(s.spec); setProps(s.props); setLabs(s.labs); } } catch {} }, []);
  useEffect(() => { localStorage.setItem(KEY, JSON.stringify({ question, spec, props, labs })); }, [question, spec, props, labs]);
  useEffect(() => {
    if (!resolved) return;
    const ctl = new AbortController();
    api<{ stale_models: Stale[] }>("research/specimen/diff", { before: resolved.spec, after: spec }, undefined, ctl.signal)
      .then(r => setStale(r.stale_models), () => {});
    return () => ctl.abort();
  }, [spec, resolved]);

  const note = (m: string) => setLog(l => [...l, new Date().toISOString().slice(11, 19) + " " + m]);
  async function run() {
    setError(""); setBusy("Running investigation");
    try {
      const body = { specimen_id: spec.specimen_id, material: spec.material, strain_percent: spec.strain_percent, strain_uncertainty_percent: spec.strain_uncertainty_percent, temperature_K: spec.temperature_K, magnetic_field_T: spec.magnetic_field_T };
      const r = await api<Resolved>("research/specimen/resolve", body); setResolved({ spec: { ...spec }, data: r }); setStale([]); note("specimen-record-v1 resolved");
      const d = { material: spec.material, wavelength_A: 1.540593 };
      const s = await api<Sweep>("research/design", { ...d, mode: "sweep", strain_range_percent: [-2, 2], points: 41 }); setSweep(s); note("bragg-peak-position-v1 sweep, 41 points");
      const m = await api<MC>("research/design", { ...d, mode: "monte_carlo", strain_percent: spec.strain_percent, strain_sigma_percent: spec.strain_uncertainty_percent, samples: 5000, seed: 1 }); setMc(m); note("Monte Carlo, n=5000, seed=1");
    } catch (e) { setError(e instanceof Error ? e.message : "Computation failed"); }
    setBusy("");
  }
  const toggle = (list: string[], v: string, set: (l: string[]) => void) => set(list.includes(v) ? list.filter(x => x !== v) : [...list, v]);
  const num = (k: keyof Spec) => (e: React.ChangeEvent<HTMLInputElement>) => { if (e.target.value !== "" && Number.isFinite(e.target.valueAsNumber)) setSpec({ ...spec, [k]: e.target.valueAsNumber }); };

  const report = () => {
    if (!resolved) return "";
    const r = resolved.data;
    return `# Research investigation\n\n**Question:** ${question}\n\n## Specimen\n- ID: ${spec.specimen_id}\n- Material: ${r.structure}\n- Composition: ${JSON.stringify(r.composition)}\n- Strain: ${resolved.spec.strain_percent} % ± ${resolved.spec.strain_uncertainty_percent} % (user-supplied)\n- a = ${r.lattice_parameters.a.toFixed(6)} Å, V = ${r.volume_A3.toFixed(4)} ± ${r.volume_uncertainty_A3.toFixed(4)} Å³\n- Provenance: ${r.provenance}\n\n## Results (calculated, kinematic Bragg peak position, Cu Kα1 1.540593 Å)\n${mc ? `- (111) 2θ nominal ${mc.nominal_deg.toFixed(4)}°, Monte Carlo std ${mc.std_deg.toFixed(4)}° (linearised ${mc.linearised_std_deg.toFixed(4)}°), 95 % interval [${mc.percentile_2p5_deg.toFixed(4)}, ${mc.percentile_97p5_deg.toFixed(4)}]°, n=${mc.n}, seed=${mc.seed}\n` : ""}\n## Limitations\n${r.notes.map(n => "- " + n).join("\n")}\n- Simulated results; no experimental data were analysed.\n\n## Log\n${log.map(l => "- " + l).join("\n")}\n`;
  };

  return <><Navigation /><main className="workspace"><div className="workbench-title"><div><p className="eyebrow">Research Studio</p><h1>Research investigation</h1></div></div>
    <div className="panels">
      <section className="panel panel-content"><h2>Investigation</h2>
        <label>Scientific question<textarea value={question} maxLength={400} rows={3} onChange={e => setQuestion(e.target.value)} /></label>
        <label>Specimen identifier<input value={spec.specimen_id} maxLength={64} pattern="[A-Za-z0-9._\-]+" onChange={e => setSpec({ ...spec, specimen_id: e.target.value })} /></label>
        <label>Material<select value={spec.material} onChange={e => setSpec({ ...spec, material: e.target.value })}>{["Si", "C-diamond", "Cu", "NaCl"].map(m => <option key={m}>{m}</option>)}</select></label>
        <label>Isotropic strain (%)<input type="number" step="0.1" min={-3} max={3} value={spec.strain_percent} onChange={num("strain_percent")} /></label>
        <label>Strain standard uncertainty (%)<input type="number" step="0.01" min={0} max={1} value={spec.strain_uncertainty_percent} onChange={num("strain_uncertainty_percent")} /></label>
        <label>Temperature (K)<input type="number" min={1} value={spec.temperature_K} onChange={num("temperature_K")} /></label>
        <label>Magnetic field (T)<input type="number" step="0.01" value={spec.magnetic_field_T} onChange={num("magnetic_field_T")} /></label>
        <fieldset><legend>Properties of interest</legend>{PROPERTIES.map(p => <label key={p} style={row}><input type="checkbox" style={box} checked={props.includes(p)} onChange={() => toggle(props, p, setProps)} /> {p}</label>)}</fieldset>
        <fieldset><legend>Laboratories</legend>{LABS.map(l => <label key={l} style={row}><input type="checkbox" style={box} checked={labs.includes(l)} onChange={() => toggle(labs, l, setLabs)} /> {l}</label>)}</fieldset>
        <button className="primary" disabled={!!busy} onClick={() => void run()}>Run investigation</button>
        {busy && <p role="status">{busy}…</p>}{error && <p className="error" role="alert">{error}</p>}
        <p>Experimental data import and hypothesis comparison are not yet available in the Studio. Results below are simulated.</p>
      </section>
      <section className="panel panel-content"><h2>Peak position versus strain (calculated)</h2>
        {sweep ? <Plot x={sweep.strain_percent} y={sweep.two_theta_deg} xl="Strain (%)" yl="2θ of (111) (°)" /> : <p>Run an investigation to compute the sweep.</p>}
        {sweep && <p>Analytic sensitivity at 0 % strain: {sweep.sensitivity_deg_per_unit_strain[20].toFixed(3)}° per unit strain (≈ {(sweep.sensitivity_deg_per_unit_strain[20] / 100).toFixed(4)}° per 1 % strain).</p>}
        {mc && <p>Monte Carlo at {spec.strain_percent} % ± {spec.strain_uncertainty_percent} %: 2θ = {mc.mean_deg.toFixed(4)}° ± {mc.std_deg.toFixed(4)}° (linearised ± {mc.linearised_std_deg.toFixed(4)}°).</p>}
      </section>
      <aside className="panel panel-content"><h2>Specimen record</h2>
        {resolved ? <><p>{resolved.data.structure}</p><p><code>{JSON.stringify(resolved.data.composition)}</code></p>
          <p>a = {resolved.data.lattice_parameters.a.toFixed(5)} Å<br />V = {resolved.data.volume_A3.toFixed(3)} ± {resolved.data.volume_uncertainty_A3.toFixed(3)} Å³</p>
          <p>{resolved.data.provenance}</p>{resolved.data.notes.map(n => <p key={n}>{n}</p>)}
          <h3>Models needing recalculation</h3>
          {stale.length ? <ul>{stale.map(s => <li key={s.model}><code>{s.model}</code> — {s.changed.join(", ")}{s.implemented ? "" : " (not yet implemented)"}</li>)}</ul> : <p>None. Computed results match the current specimen.</p>}
          <a className="button" download={spec.specimen_id + "-report.md"} href={"data:text/markdown;charset=utf-8," + encodeURIComponent(report())}>Export Markdown report</a></> : <p>No specimen resolved yet.</p>}
      </aside>
    </div>
    <details className="panel section" open><summary>Computation log</summary>{log.length ? log.map((l, i) => <p key={i}><code>{l}</code></p>) : <p>No computations yet.</p>}</details>
  </main></>;
}

function Plot({ x, y, xl, yl }: { x: number[]; y: number[]; xl: string; yl: string }) {
  const [x0, x1, y0, y1] = [Math.min(...x), Math.max(...x), Math.min(...y), Math.max(...y)];
  const px = (v: number) => 50 + 410 * (v - x0) / (x1 - x0 || 1), py = (v: number) => 200 - 180 * (v - y0) / (y1 - y0 || 1);
  return <svg className="plot" viewBox="0 0 480 250" role="img" aria-label={`${yl} versus ${xl}`}>
    <path d="M50 20V200H460" stroke="var(--muted)" fill="none" />
    <polyline points={x.map((v, i) => px(v) + "," + py(y[i])).join(" ")} stroke="var(--accent)" strokeWidth="2" fill="none" />
    <text x="255" y="240" textAnchor="middle" fill="var(--muted)" fontSize="11">{xl}: {x0} to {x1}</text>
    <text x="4" y="14" fill="var(--muted)" fontSize="11">{yl}: {y0.toFixed(2)} to {y1.toFixed(2)}</text></svg>;
}
