"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { laboratories } from "./laboratories";

const Scene = dynamic(() => import("./scene"), { ssr: false });

export default function Observatory() {
  const router = useRouter();
  function open(index: number) { if (index) router.push("/laboratory/" + laboratories[index-1].name.toLowerCase()); else setSelected(0); }
  const [selected, setSelected] = useState(0);
  const [paused, setPaused] = useState(false);
  const [reset, setReset] = useState(0);
  const [webgl, setWebgl] = useState(false);
  const lab = laboratories[selected - 1];
  return <section className="observatory" aria-label="Laboratory observatory">
    <div className="observatory-heading">
      <h1>Making the invisible physics visible.</h1>
      <div className="row"><Link className="button primary" href="/laboratory/crystal">Enter the Laboratory</Link>
        <a href="#method">Explore the science</a></div>
    </div>
    <div className="orbit-stage">
      {!webgl && <svg className="orbit-fallback" viewBox="0 0 640 400" aria-hidden="true">
        <ellipse cx="320" cy="200" rx="258" ry="137" fill="none" stroke="var(--grid)"/>
        <ellipse cx="320" cy="200" rx="103" ry="65" fill="none" stroke="var(--gold)" transform="rotate(-25 320 200)"/>
        <path d="M320 127 390 200 320 274 250 200Z M250 200H390 M320 127V274" fill="none" stroke="var(--accent)"/>
        {laboratories.map((item, i) => {
          const phase = i * Math.PI / 4;
          const x = 320 + 258 * Math.cos(phase);
          const y = 200 + 137 * Math.sin(phase);
          return <g onClick={() => open(i + 1)} style={{cursor:"pointer"}} key={item.name} transform={'translate(' + x + ' ' + y + ')'}>
            <circle r="20" fill="var(--surface)" stroke="var(--gold)"/>
            <text fill="var(--text)" textAnchor="middle" dominantBaseline="central">{i + 1}</text>
          </g>;
        })}
      </svg>}
      <Scene selected={selected} onSelect={open} paused={paused} reset={reset} onReady={setWebgl} />
      <div className="orbit-actions row">
        {webgl && <><button onClick={() => setPaused(value => !value)}>{paused ? "Resume orbit" : "Pause orbit"}</button>
          <button onClick={() => { setSelected(0); setReset(value => value + 1); }}>Reset view</button></>}
      </div>
      <div className="orbit-detail" aria-live="polite">
        {lab ? <><strong>{lab.name} · {lab.model}</strong><p>{lab.description}</p>
          {"href" in lab && <Link href={lab.href}>Open {lab.name} ↗</Link>}</>
          : <p>{webgl ? "Illustrative models · Drag to orbit · Select a structure or use the dock" : "Select a laboratory from the dock"}</p>}
      </div>
    </div>
    <nav className="orbit-dock" aria-label="Laboratories">
      <button aria-pressed={selected === 0} onClick={() => setSelected(0)}><span>00</span> Overview</button>
      {laboratories.map((item, i) => <Link className="button" key={item.name} href={"/laboratory/" + item.name.toLowerCase()}>
        <span>{String(i + 1).padStart(2, "0")}</span> {item.name}
      </Link>)}
    </nav>
  </section>;
}
