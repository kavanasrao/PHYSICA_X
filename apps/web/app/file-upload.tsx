"use client";

import { useId, useRef, useState } from "react";

export type Upload = { name: string; size: number };

export default function FileUpload({ label, formats, value, load, clear, disabled }: {
  label: string; formats: string[]; value: Upload | null; load: (file: File) => Promise<void>;
  clear: () => void; disabled: boolean;
}) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  async function accept(file?: File) {
    if (!file || disabled) return;
    setError("");
    if (!formats.some(ext => file.name.toLowerCase().endsWith(ext))) {
      setError("Choose " + formats.join(", ") + ".");
      return;
    }
    try { await load(file); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "File could not be read."); }
    finally { if (input.current) input.current.value = ""; }
  }
  return <div className="upload-control">
    <input ref={input} className="visually-hidden" type="file" id={id} accept={formats.join(",")} disabled={disabled}
      aria-describedby={id + "-formats"} onChange={event => void accept(event.currentTarget.files?.[0])}/>
    <label className="upload-zone" htmlFor={id} data-dragging={dragging}
      onDragOver={event => { event.preventDefault(); if (!disabled) setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={event => { event.preventDefault(); setDragging(false); void accept(event.dataTransfer.files[0]); }}>
      <span aria-hidden="true">↑</span>
      <strong>{label}</strong>
      <small id={id + "-formats"}>{formats.join(" · ")} · Drop or browse</small>
    </label>
    {value && <div className="upload-file"><span><strong>{value.name}</strong><small>{value.size.toLocaleString()} bytes · Loaded</small></span>
      <button type="button" disabled={disabled} onClick={() => { clear(); setError(""); }}>Remove</button></div>}
    {error && <p className="error" role="alert">{error}</p>}
  </div>;
}
