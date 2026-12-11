import type { Metadata } from "next";
import "./style.css";
import "katex/dist/katex.min.css";

export const metadata: Metadata = {
  title: "PHYSICA-X",
  description: "A scientific workbench for crystal geometry and X-ray diffraction.",
};

const theme = "try{document.documentElement.dataset.theme=localStorage.getItem('theme')||'system'}catch{}";

export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" suppressHydrationWarning><head><script dangerouslySetInnerHTML={{ __html: theme }} /></head><body>{children}</body></html>;
}
