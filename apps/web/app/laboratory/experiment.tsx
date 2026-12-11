"use client";
import {useState,useEffect} from "react";
import Link from "next/link";
import Navigation from "../navigation";
import {models,calculate,type Lab} from "./models";

export default function Experiment({lab}:{lab:Lab}) {
  const [title,label,min,max,equation,assumptions]=models[lab];
  const [parameter,setParameter]=useState<number>(min);
  const [point,setPoint]=useState(0);
  useEffect(()=>{
    const saved=sessionStorage.getItem("experiment/"+lab);
    const value=Number(saved);
    setParameter(saved!==null && Number.isInteger(value) && value>=min && value<=max?value:min);
    setPoint(0);
  },[lab,min,max]);
  const output=calculate(lab,parameter);
  const {points,axes,result,quantity}=output;
  const x=points.map(v=>v[0]),y=points.map(v=>v[1]);
  const coordinate=(v:number,values:number[]) => (v-Math.min(...values))/(Math.max(...values)-Math.min(...values)||1);
  const inspected=points[Math.min(point,points.length-1)];
  const report={lab,title,parameter:{label,value:parameter},equation,assumptions,source:"Deterministic model calculation",...output};
  return <><Navigation/><main className="workspace"><div className="workbench-title"><div><p className="eyebrow">{lab} laboratory</p><h1>{title}</h1></div></div>
    <div className="panels"><section className="panel panel-content"><h2>Model input</h2><label>{label}<output> {parameter}</output>
    <input type="range" min={min} max={max} value={parameter} onChange={e=>{const value=e.target.valueAsNumber;setParameter(value);sessionStorage.setItem("experiment/"+lab,String(value));}}/></label><p>{assumptions}</p></section>
    <section className="panel panel-content"><h2>{axes[1]}</h2><svg className="plot" viewBox="0 0 480 240" role="img" aria-label={axes.join(" versus ")}>
    <path d="M20 10V220H465" stroke="var(--muted)" fill="none"/><polyline points={points.map(([a,b])=>[20+440*coordinate(a,x),220-200*coordinate(b,y)].join(",")).join(" ")} stroke="var(--accent)" strokeWidth="2" fill="none"/>
    <circle cx={20+440*coordinate(inspected[0],x)} cy={220-200*coordinate(inspected[1],y)} r="4" fill="var(--gold)"/></svg>
    <label>Inspect plotted point<input type="range" min="0" max={points.length-1} value={point} onChange={e=>setPoint(e.target.valueAsNumber)}/></label>
    <p>{axes[0]} · {inspected[0].toPrecision(5)}<br/>{axes[1]} · {inspected[1].toPrecision(5)}</p></section>
    <aside className="panel panel-content"><h2>Numerical result</h2><p>{quantity}</p><strong>{result.toPrecision(6)}</strong><p><code>{equation}</code></p>
    <a className="button" download={lab+"-analysis.json"} href={"data:application/json;charset=utf-8,"+encodeURIComponent(JSON.stringify(report,null,2))}>Export calculation</a></aside></div>
    <details className="panel section"><summary>Calculation record</summary><p>{points.length} calculated points · {title}</p><p>{assumptions}</p>{lab==="knowledge" && <Link href="/laboratory/crystal">Explore diffraction in Crystal</Link>}</details>
  </main></>;
}
