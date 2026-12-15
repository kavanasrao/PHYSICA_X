"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import katex from "katex";
import { FormEvent, useEffect, useState } from "react";
import Navigation from "../navigation";
import FileUpload, { type Upload } from "../file-upload";
import { api, auth } from "../client";

const Viewer = dynamic(() => import("./viewer"), { ssr: false, loading: () => <p>Loading cell view…</p> });
type Vec = [number, number, number];
type Crystal = {
  model_id: string; source: string; provenance: string; volume_A3: number;
  lattice_A: Vec[]; reciprocal_inv_A: Vec[]; positions_A: Vec[]; species: string[]; atomic_numbers: number[]; fractional: Vec[];
  assumptions: string[]; reflections: {hkl: Vec; d: number; two_theta: number; reference_two_theta: number | null; intensity: number}[];
};
type Fit = {
  model_id: string; status: string; source: string; rmse: number; chi2_red: number | null;
  x: number[]; observed: number[]; y_calc: number[]; background: number[]; residual: number[]; warnings: string[];
  peaks: {two_theta:number; two_theta_err:number|null; fwhm:number; fwhm_err:number|null}[];
};
type CrystalInput = { wavelength_A: number; strain_percent: number; cif?: string };
type Snapshot = { inputs: CrystalInput; crystal: Crystal; fit: Fit | null; fitInputs: ScanInput | null };
type ScanInput = {
  two_theta_deg:number[]; intensity:number[]; sigma?:number[]; centers_deg:number[]; wavelength_A:number;
  source:"measured" | "synthetic";
};
type Investigation = {
  run_id: string; workflow_version: string;
  events: {role: string; status: string; duration_ms: number;
    evidence: { observation: string; tool: string; values: Record<string, unknown> }}[];
};
type Project = { id: string; name: string; snapshot: Snapshot };
const baseInputs = { wavelength_A: 1.540593, strain_percent: 0 };

function parseScan(text: string) {
  const rows = text.split(/\r?\n/).map(line => line.trim()).filter(line => line && !line.startsWith("#"));
  if (/^2theta_deg[\s,]+intensity(?:[\s,]+sigma)?$/i.test(rows[0] ?? "")) rows.shift();
  const data = rows.map(row => row.split(/\s*,\s*|\s+/).map(value => value === "" ? NaN : Number(value)));
  const columns = data[0]?.length;
  if (data.length < 20 || data.length > 5000 || ![2,3].includes(columns) ||
      data.some(row => row.length !== columns || row.some(value => !Number.isFinite(value)))) {
    throw new Error("Use 20–5000 numeric rows with angle, intensity and optional sigma columns.");
  }
  return { two_theta_deg: data.map(row => row[0]), intensity: data.map(row => row[1]),
    sigma: columns === 3 ? data.map(row => row[2]) : undefined };
}

function Trace({ x, series, title, units }: {
  x: number[]; series: { values:number[]; color:string; name:string; dash?:string }[]; title:string; units:string;
}) {
  const [window, setWindow] = useState<[number, number] | null>(null);
  const [cursor, setCursor] = useState<number | null>(null);
  const last = x.length - 1;
  const start = Math.min(window?.[0] ?? 0, last - 1);
  const end = Math.min(window?.[1] ?? last, last);
  const span = end - start;
  const values = series.flatMap(trace => trace.values.slice(start, end + 1));
  const low = Math.min(...values);
  const high = Math.max(...values, low + Number.EPSILON * Math.max(1, Math.abs(low)));
  const sx = (v:number) => 86 + 565 * (v - x[start]) / (x[end] - x[start]);
  const sy = (v:number) => 207 - 182 * (v - low) / (high - low || 1);
  const indicated = cursor !== null && cursor >= start && cursor <= end ? cursor : null;
  function pan(direction: number) {
    const next = Math.max(0, Math.min(last - span, start + direction * Math.max(1, Math.round(span / 4))));
    setWindow([next, next + span]);
  }
  return <figure className="scientific-plot">
    <figcaption><strong>{title}</strong> &middot; {units}</figcaption>
    <div className="row plot-actions">
      <button type="button" disabled={span < 6} onClick={() => {
        const trim = Math.max(1, Math.floor(span / 4));
        setWindow([start + trim, end - trim]);
      }}>Zoom in</button>
      <button type="button" disabled={start === 0} onClick={() => pan(-1)}>Pan left</button>
      <button type="button" disabled={end === last} onClick={() => pan(1)}>Pan right</button>
      <button type="button" disabled={!window} onClick={() => { setWindow(null); setCursor(null); }}>Reset plot</button>
    </div>
    <svg className="plot" viewBox="0 0 680 250" role="img" tabIndex={0} aria-label={title + " by two theta in degrees. Use arrow keys to inspect values."}
      onPointerLeave={() => setCursor(null)}
      onPointerMove={event => {
        const box = event.currentTarget.getBoundingClientRect();
        const position = ((event.clientX - box.left) / box.width * 680 - 86) / 565;
        if (position < 0 || position > 1) { setCursor(null); return; }
        const angle = x[start] + position * (x[end] - x[start]);
        let lo = start, hi = end;
        while (hi - lo > 1) {
          const mid = Math.floor((hi + lo) / 2);
          if (x[mid] < angle) lo = mid; else hi = mid;
        }
        setCursor(angle - x[lo] < x[hi] - angle ? lo : hi);
      }}
      onKeyDown={event => {
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
        event.preventDefault();
        setCursor(Math.max(start, Math.min(end, (indicated ?? start) + (event.key === "ArrowLeft" ? -1 : 1))));
      }}>
      <path d="M86 25V207H651" stroke="var(--grid)" fill="none"/>
      {[0, .25, .5, .75, 1].map(t => <g key={t}>
        <line x1="86" x2="651" y1={sy(low + t * (high - low))} y2={sy(low + t * (high - low))} stroke="var(--grid)" opacity=".45"/>
        <text x="78" y={sy(low + t * (high - low)) + 4} textAnchor="end">{(low + t * (high - low)).toPrecision(3)}</text>
        <text x={86 + 565 * t} y="226" textAnchor="middle">{(x[start] + t * (x[end] - x[start])).toFixed(2)}</text>
      </g>)}
      <text x="370" y="247" textAnchor="middle">2&theta; (deg)</text>
      {series.map(trace => <polyline key={trace.name} fill="none" stroke={trace.color} strokeWidth="1.3" strokeDasharray={trace.dash}
        points={trace.values.slice(start, end + 1).map((v,i) => sx(x[start+i]).toFixed(2) + "," + sy(v).toFixed(2)).join(" ")}/>)}
      {indicated !== null && <line x1={sx(x[indicated])} x2={sx(x[indicated])} y1="25" y2="207" stroke="var(--text)" strokeDasharray="3 3"/>}
    </svg>
    <div className="row plot-legend">{series.map(trace => <span key={trace.name}><b style={{color:trace.color}}>{trace.dash ? "\u2504" : "\u2501"}</b> {trace.name}</span>)}</div>
    <output className="plot-readout">{indicated !== null ? x[indicated].toFixed(4) + "\u00b0 \u00b7 " +
      series.map(trace => trace.name + " " + trace.values[indicated].toPrecision(5)).join(" \u00b7 ") : "Hover or use arrow keys to inspect points."}</output>
  </figure>;
}



export function Workbench({mode}: {mode?: "crystal" | "metrology"}) {
  const [inputs, setInputs] = useState<CrystalInput>(baseInputs);
  const [computed, setComputed] = useState<CrystalInput>(baseInputs);
  const [crystal, setCrystal] = useState<Crystal | null>(null);
  const [fit, setFit] = useState<Fit | null>(null);
  const [fitInputs, setFitInputs] = useState<ScanInput | null>(null);
  const [scan, setScan] = useState("");
  const [cifFile, setCifFile] = useState<Upload | null>(null);
  const [scanFile, setScanFile] = useState<Upload | null>(null);
  const [view, setView] = useState<"cell" | "powder">("cell");
  const [centers, setCenters] = useState("");
  const [source, setSource] = useState<ScanInput["source"]>("measured");
  const [fitWavelength, setFitWavelength] = useState(baseInputs.wavelength_A);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [token, setToken] = useState("");
  const [projects, setProjects] = useState<Project[]>([]);
  const [name, setName] = useState("");
  const [status, setStatus] = useState("");
  const [investigation, setInvestigation] = useState<Investigation | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    api<Crystal>("crystal/analyze", baseInputs, undefined, controller.signal).then(setCrystal)
      .catch(error => { if (!controller.signal.aborted) setError(error.message); });
    const listener = auth?.auth.onAuthStateChange((_, session) => {
      setToken(session?.access_token ?? "");
      if (!session) setProjects([]);
    });
    return () => { controller.abort(); listener?.data.subscription.unsubscribe(); };
  }, []);

  async function run(label: string, operation: () => Promise<void>) {
    setError(""); setStatus(""); setBusy(label);
    try { await operation(); }
    catch (error) { setError(error instanceof Error ? error.message : "Request failed."); }
    finally { setBusy(""); }
  }
  async function loadFile(file: File, kind: "CIF" | "scan") {
    if (file.size > (kind === "CIF" ? 32768 : 512000)) throw new Error("File exceeds the supported size.");
    const text = await file.text();
    if (kind === "CIF") {
      setInputs(previous => ({ ...previous, cif: text }));
      setCifFile({ name: file.name, size: file.size });
    } else {
      parseScan(text);
      setScan(text);
      setScanFile({ name: file.name, size: file.size });
    }
  }
  function useReference() {
    setInputs(previous => ({ ...previous, cif: undefined }));
    setCifFile(null);
  }
  function calculate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run("Calculating reflections", async () => {
      setCrystal(await api<Crystal>("crystal/analyze", inputs));
      setComputed(inputs);
      setInvestigation(null);
    });
  }
  function fitScan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run("Fitting XRD peaks", async () => {
      const request = { ...parseScan(scan), centers_deg: centers.trim().split(/[\s,]+/).map(Number),
        wavelength_A: fitWavelength, source };
      const result = await api<Fit>("xrd/fit", request);
      setFit(result); setFitInputs(request);
      setInvestigation(null);
    });
  }
  const snapshot = crystal ? { inputs: computed, crystal, fit, fitInputs } : null;
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(snapshot, null, 2)], {type:"application/json"}));
    const link = document.createElement("a"); link.href = url; link.download = "physica-x-analysis.json"; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async function reopen(id: string) {
    const project = await api<Project>("projects/" + id, undefined, token);
    const saved = project.snapshot;
    setCifFile(null); setScanFile(null); setName(project.name); setInputs(saved.inputs); setComputed(saved.inputs); setCrystal(saved.crystal);
    setFit(saved.fit); setFitInputs(saved.fitInputs);
    setInvestigation(null);
    if (saved.fitInputs) {
      const scan = saved.fitInputs;
      setScan(scan.two_theta_deg.map((x,i) => [x, scan.intensity[i], ...(scan.sigma ? [scan.sigma[i]] : [])].join(",")).join("\n"));
      setCenters(scan.centers_deg.join(", ")); setSource(scan.source); setFitWavelength(scan.wavelength_A);
    } else { setScan(""); setCenters(""); setSource("measured"); setFitWavelength(baseInputs.wavelength_A); }
    setStatus("Opened " + project.name);
  }

  return <><Navigation />
    <main className="workspace">
      <div className="workbench-title"><div><p className="eyebrow">{mode === "metrology" ? "Metrology laboratory" : "Crystal laboratory"}</p><h1>{mode === "metrology" ? "Powder scan analysis" : "Crystal & Diffraction"}</h1></div><Link className="button" href={mode === "metrology" ? "/laboratory/crystal" : "/laboratory/metrology"}>{mode === "metrology" ? "Inspect crystal" : "Fit a powder scan"}</Link></div>
      <div className="workbench-status" role="status">{busy || status || (!crystal && !error ? "Loading silicon reference…" : "")}</div>
      {error && <p className="error" role="alert">{error}</p>}
      {mode !== "metrology" && <div className="panels">
        <details className="panel workbench-side" open><summary>Crystal inputs</summary>
          <form className="stack panel-content" onSubmit={calculate}>
          <label>Structure<select value={inputs.cif ? "cif" : "silicon"} onChange={event => {
            if (event.target.value === "silicon") useReference();
          }}><option value="silicon">Silicon reference</option>{inputs.cif && <option value="cif">Uploaded CIF</option>}</select></label>
          <FileUpload label="CIF structure" formats={[".cif"]} value={cifFile} disabled={!!busy} load={file => loadFile(file, "CIF")} clear={useReference}/>
          <p className="muted">{inputs.cif ? "CIF selected" : "Silicon reference selected"}</p>
          <label>Wavelength (Å)<input type="number" required min=".5" max="5" step="any" value={inputs.wavelength_A} onChange={e => setInputs({...inputs,wavelength_A: e.target.valueAsNumber})}/></label>
          <label>Isotropic strain (%) <output>{inputs.strain_percent.toFixed(2)}</output><input type="range" aria-label="Isotropic strain (%)" min="-3" max="3" step=".01" value={inputs.strain_percent} onChange={e => setInputs({...inputs,strain_percent: e.target.valueAsNumber})}/></label>
          <button className="primary" disabled={!!busy}>Calculate diffraction</button>
        </form></details>
        <section className="panel visual-workspace" aria-label="Visualization">
          <div className="view-switch" role="group" aria-label="Crystal visualization">
            <button type="button" aria-pressed={view === "cell"} onClick={() => setView("cell")}>Unit cell</button>
            <button type="button" aria-pressed={view === "powder"} onClick={() => setView("powder")}>Powder reflections</button>
          </div>
          {crystal && <div className="stack" hidden={view !== "cell"}>
          <Viewer lattice={crystal.lattice_A} positions={crystal.positions_A} species={crystal.species} atomicNumbers={crystal.atomic_numbers} fractional={crystal.fractional}/>
          <div className="row"><span>{crystal.volume_A3.toFixed(4)} Å³</span><span>{computed.strain_percent}% applied strain</span></div>
          <details><summary>Cell coordinates and reciprocal basis</summary><div className="scroll">
            <p>Real basis (Å)</p>{crystal.lattice_A.map((v,i) => <div key={i}><code>{v.map(x => x.toFixed(6)).join("  ")}</code></div>)}
            <p>Reciprocal basis (Å⁻¹)</p>{crystal.reciprocal_inv_A.map((v,i) => <div key={i}><code>{v.map(x => x.toFixed(6)).join("  ")}</code></div>)}
            <p>Cartesian atom positions (Å)</p>{crystal.positions_A.map((v,i) => <div key={i}><code>{crystal.species[i]} {v.map(x => x.toFixed(6)).join("  ")}</code></div>)}
          </div></details>
        </div>}
      {crystal && <section className="panel-content" hidden={view !== "powder"}><h2>Calculated powder reflections</h2>
        <svg className="plot" viewBox="0 0 680 190" role="img" aria-label="Calculated relative diffraction intensity from five to 120 degrees two theta">
          <path d="M65 20V151H650" fill="none" stroke="var(--grid)"/>
          <text x="58" y="25" textAnchor="end">100</text><text x="58" y="153" textAnchor="end">0</text>
          <text x="350" y="180" textAnchor="middle">2θ (deg), relative intensity (%)</text>
          {crystal.reflections.map((r,i) => <line key={i} x1={65 + (r.two_theta-5)*585/115} x2={65 + (r.two_theta-5)*585/115} y1={151} y2={151-r.intensity*1.31} stroke="var(--accent)" strokeWidth="2"><title>({r.hkl.join(" ")}) {r.two_theta.toFixed(4)}°</title></line>)}
        </svg>
        <div className="scroll"><table><thead><tr><th>hkl</th><th>d (Å)</th><th>2θ (°)</th><th>Shift (°)</th><th>Relative intensity (%)</th></tr></thead><tbody>
          {crystal.reflections.map((p,i) => <tr key={i}><td>({p.hkl.join(" ")})</td><td>{p.d.toFixed(5)}</td><td>{p.two_theta.toFixed(5)}</td><td>{p.reference_two_theta === null ? "—" : (p.two_theta - p.reference_two_theta).toFixed(5)}</td><td>{p.intensity.toFixed(2)}</td></tr>)}
        </tbody></table></div>
      </section>}
        </section>
        <details className="panel evidence workbench-side" open><summary>Model & evidence</summary><div className="panel-content">
          <p dangerouslySetInnerHTML={{__html:katex.renderToString(String.raw`\lambda=2d_{hkl}\sin\theta`)}}/>
          <p>λ is wavelength and d is plane spacing, both in Å. θ is half the plotted scattering angle. First-order diffraction is assumed.</p>
          {crystal && <><p>{crystal.provenance}</p><p>Calculated at λ = {computed.wavelength_A} Å.</p><ul>{crystal.assumptions.map(item => <li key={item}>{item}</li>)}</ul></>}
        </div></details>
      </div>}
      {mode !== "crystal" && <section id="xrd" className="panel section"><h2>Fit a powder scan</h2>
        <form onSubmit={fitScan} className="stack">
          <p>Use one wavelength and an increasing 2θ grid in degrees. Supply angle and intensity columns, with optional one-standard-deviation intensity errors.</p>
          <div className="row"><FileUpload label="Scan file" formats={[".csv", ".txt", ".xy"]} value={scanFile} disabled={!!busy} load={file => loadFile(file, "scan")} clear={() => { setScan(""); setScanFile(null); }}/>
            <label>Data source<select value={source} onChange={e => setSource(e.target.value as ScanInput["source"])}><option value="measured">Measured</option><option value="synthetic">Synthetic</option></select></label>
            <label>Scan wavelength (Å)<input type="number" required min=".5" max="5" step="any" value={fitWavelength} onChange={e => setFitWavelength(e.target.valueAsNumber)}/></label></div>
          <label>Scan rows<textarea value={scan} onChange={e => { setScan(e.target.value); setScanFile(null); }} required rows={4}/></label>
          <label>Initial peak centers (° 2θ, up to eight)<input value={centers} required onChange={e => setCenters(e.target.value)}/></label>
          <div><button className="primary" disabled={!!busy}>Fit peaks</button></div>
        </form>
        {fit && <div className="section">
          <p>{fit.source} scan · {fit.status} · RMSE {fit.rmse.toPrecision(4)}{fit.chi2_red !== null && " · reduced χ² " + fit.chi2_red.toPrecision(4)}</p>
          <Trace x={fit.x} units="input intensity units" title="Observed scan and fit" series={[
            {values:fit.observed,color:"var(--accent)",name:"Observed"}, {values:fit.y_calc,color:"var(--gold)",name:"Fitted",dash:"6 3"},
            {values:fit.background,color:"var(--muted)",name:"Background",dash:"2 4"}]} />
          <Trace x={fit.x} units="input intensity units" title="Residual · observed minus fit" series={[{values:fit.residual,color:"var(--accent)",name:"Residual"}]}/>
          <div className="scroll"><table><thead><tr><th>2θ (°)</th><th>Local 1σ (°)</th><th>FWHM (°)</th><th>Local 1σ (°)</th></tr></thead><tbody>
            {fit.peaks.map((peak,i) => <tr key={i}><td>{peak.two_theta.toFixed(5)}</td><td>{peak.two_theta_err?.toPrecision(3) ?? "—"}</td><td>{peak.fwhm.toFixed(5)}</td><td>{peak.fwhm_err?.toPrecision(3) ?? "—"}</td></tr>)}
          </tbody></table></div><ul>{fit.warnings.map((warning,i) => <li key={i}>{warning}</li>)}</ul>
        </div>}
      </section>}
      <details className="panel section workbench-side"><summary>Scientific investigation & logs</summary><div className="panel-content">
        <p>Run the five deterministic roles with the last calculated cell and fitted scan.</p>
        <button disabled={!crystal || !fitInputs || !!busy} onClick={() => void run("Running investigation", async () => {
          setInvestigation(null);
          setInvestigation(await api<Investigation>("agents/run", { crystal: computed, scan: fitInputs }));
        })}>Run investigation</button>
        {investigation && <ol className="investigation-graph" aria-label="Executed workflow">
          {investigation.events.map(event => <li key={event.role}>
            <strong>{event.role}</strong>
            <p>{event.status} · {event.duration_ms.toFixed(2)} ms · <code>{event.evidence.tool}</code></p>
            <p>{event.evidence.observation}</p>
            <details><summary>Numerical results and evidence</summary>
              <pre tabIndex={0}>{JSON.stringify(event.evidence.values, null, 2)}</pre>
            </details>
          </li>)}
        </ol>}
      </div></details>
      <section className="panel section"><h2>Results & projects</h2><div className="row">
        <button disabled={!snapshot || !!busy} onClick={download}>Export analysis JSON</button>
        {token ? <><button disabled={!!busy} onClick={() => void run("Loading projects", async () => setProjects(await api<Project[]>("projects", undefined, token)))}>List private projects</button>
          <form className="row" onSubmit={event => {
            event.preventDefault();
            void run("Saving project", async () => {
              const project = await api<Project>("projects", {name, snapshot}, token);
              setProjects(previous => [project, ...previous]); setStatus("Saved " + project.name);
            });
          }}><label>Project name<input required maxLength={100} value={name} onChange={e => setName(e.target.value)}/></label>
            <button disabled={!snapshot || !!busy}>Save private snapshot</button></form></> : <Link href="/account">Sign in to save private projects</Link>}
        </div>{projects.length > 0 && <ul>{projects.map(project => <li key={project.id}><button disabled={!!busy} onClick={() => void run("Opening project", () => reopen(project.id))}>{project.name}</button></li>)}</ul>}
      </section>
    </main></>;
}
