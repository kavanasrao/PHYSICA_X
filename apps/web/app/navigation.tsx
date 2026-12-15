import Link from "next/link";
import Theme from "./theme";

export default function Navigation() {
  return <header className="site-header">
    <Link className="brand" href="/">PHYSICA<span>–X</span></Link>
    <nav aria-label="Main navigation">
      <Link href="/">Observatory</Link>
      <Link href="/laboratory/crystal">Laboratory</Link>
      <Link href="/research">Research</Link>
      <Link href="/account">Account</Link>
      <Theme />
    </nav>
  </header>;
}
