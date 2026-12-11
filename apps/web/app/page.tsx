import Link from "next/link";
import Theme from "./theme";
import Observatory from "./observatory";

export default function Home() {
  return <>
    <header><Link className="brand" href="/">PHYSICA<span>–X</span></Link><nav><Link href="/lab">Laboratory</Link><Link href="/account">Account</Link><Theme /></nav></header>
    <main>
      <Observatory />
      <section id="method" className="method">
        <h2>From lattice to diffraction</h2>
        <p>The laboratory calculates reciprocal geometry and Bragg angles from the same strained cell. The XRD fitter estimates peak positions and widths, with residuals for assessing model agreement.</p>
      </section>
    </main>
  </>;
}
