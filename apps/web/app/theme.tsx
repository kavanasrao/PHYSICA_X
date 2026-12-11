"use client";

import { useEffect, useState } from "react";

export default function Theme() {
  const [dark, setDark] = useState(true);
  useEffect(() => {
    const preference = matchMedia("(prefers-color-scheme: dark)");
    function sync() {
      const theme = document.documentElement.dataset.theme;
      setDark(theme === "dark" || (theme !== "light" && preference.matches));
    }
    sync();
    preference.addEventListener("change", sync);
    return () => preference.removeEventListener("change", sync);
  }, []);

  return <button type="button" className="theme-switch" role="switch" aria-label="Dark theme"
    aria-checked={dark} title={dark ? "Switch to light theme" : "Switch to dark theme"} onClick={() => {
      const theme = dark ? "light" : "dark";
      document.documentElement.dataset.theme = theme;
      try { localStorage.setItem("theme", theme); } catch { /* The current page can still change theme. */ }
      setDark(!dark);
    }}>
    <span aria-hidden="true" className="theme-sun">☀</span><span aria-hidden="true" className="theme-moon">☾</span>
    <span aria-hidden="true" className="theme-indicator"/>
  </button>;
}
