import Navigation from "./navigation";
import Observatory from "./observatory";

export default function Home() {
  return <>
    <Navigation />
    <main>
      <Observatory />
      <section id="method" className="method">
        <h2>From lattice to diffraction</h2>
        <p>The laboratory calculates reciprocal geometry and Bragg angles from the same strained cell. The XRD fitter estimates peak positions and widths, with residuals for assessing model agreement.</p>
      </section>
    </main>
  </>;
}
