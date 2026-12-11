"use client";
import { useEffect, useState } from "react";

export default function Theme() {
  const [value, setValue] = useState("system");
  useEffect(() => setValue(document.documentElement.dataset.theme ?? "system"), []);
  return <select aria-label="Appearance" value={value} onChange={event => {
    const theme = event.target.value;
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
    setValue(theme);
  }}>
    <option value="system">System</option><option value="dark">Dark</option><option value="light">Light</option>
  </select>;
}
