"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { auth } from "../client";
import Navigation from "../navigation";

export default function Account() {
  const [email, setEmail] = useState("");
  const [mode, setMode] = useState("login");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [visiblePassword, setVisiblePassword] = useState(false);
  const [verificationSent, setVerificationSent] = useState(false);
  const [failure, setFailure] = useState(false);
  useEffect(() => {
    if (!auth) return;
    const { data: { subscription } } = auth.auth.onAuthStateChange((event, session) => {
      setEmail(session?.user.email ?? "");
      if (event === "PASSWORD_RECOVERY") setMode("update");
    });
    return () => subscription.unsubscribe();
  }, []);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!auth) return;
    const form = new FormData(event.currentTarget);
    const address = String(form.get("email") ?? "");
    const password = String(form.get("password") ?? "");
    if (mode === "signup" && password !== form.get("confirm")) {
      setFailure(true); setMessage("The passwords must match."); return;
    }
    setBusy(true);
    setFailure(false);
    setMessage("");
    try {
      const redirect = window.location.origin + "/account";
      if (mode === "signup") {
        const { data, error } = await auth.auth.signUp({ email: address, password,
          options: { emailRedirectTo: redirect, data: { display_name: form.get("name") } } });
        if (error) throw error;
        setVerificationSent(!data.session);
        setMessage(data.session ? "Account created." : "Check your inbox to verify your email address.");
      } else if (mode === "reset") {
        const { error } = await auth.auth.resetPasswordForEmail(address, { redirectTo: redirect });
        if (error) throw error;
        setMessage("If the address is registered, you’ll receive a password reset link.");
      } else if (mode === "update") {
        const { error } = await auth.auth.updateUser({ password });
        if (error) throw error;
        setMode("login"); setMessage("Password updated.");
      } else {
        const { error } = await auth.auth.signInWithPassword({ email: address, password });
        if (error) throw error;
      }
    } catch (error) { setFailure(true); setMessage(error instanceof Error ? error.message : "Authentication request failed."); }
    finally { setBusy(false); }
  }
  const title = ({ login: "Welcome back", signup: "Create account", reset: "Request password reset", update: "Set new password" } as Record<string,string>)[mode];
  return <>
    <Navigation />
    <main className="account">
      <aside className="account-visual" aria-labelledby="account-brand">
        <svg viewBox="0 0 360 290" aria-hidden="true">
          <g className="account-orbit" fill="none" stroke="var(--gold)">
            <ellipse cx="180" cy="145" rx="139" ry="65" transform="rotate(-32 180 145)"/>
            <ellipse cx="180" cy="145" rx="139" ry="65" transform="rotate(37 180 145)"/>
            <circle cx="180" cy="145" r="108" stroke="var(--grid)" strokeDasharray="3 7"/>
          </g>
          <path d="M180 73 244 109V181L180 217 116 181V109ZM116 109 180 145 244 109M180 145V217M180 73V145M116 181 180 145 244 181" fill="none" stroke="var(--accent)"/>
          <circle cx="180" cy="145" r="8" fill="var(--atom)"/>
        </svg>
        <p id="account-brand" className="brand">PHYSICA&ndash;X</p>
        <p>Explore structure and measurement through reproducible physics.</p>
      </aside>
      <section className="account-content stack">
      <h1>{!auth ? "Account access" : email && mode !== "update" ? "Account" : verificationSent ? "Verify your email" : title}</h1>
      {!auth ? <p className="notice">Account access is unavailable in this environment. Guest analyses are available.</p>
      : email && mode !== "update" ? <><p>Signed in as {email}</p><Link href="/lab">Open Laboratory</Link><button onClick={async () => {
        if (!auth) return;
        const { error } = await auth.auth.signOut();
        setMessage(error?.message ?? "Signed out.");
      }}>Sign out</button></>
      : verificationSent ? <button onClick={() => { setVerificationSent(false); setMode("login"); setMessage(""); }}>Back to sign in</button>
      : <form className="stack" onSubmit={submit} key={mode}>
        {mode === "signup" && <label>Name<input name="name" autoComplete="name" required maxLength={100}/></label>}
        {mode !== "update" && <label>Email<input name="email" type="email" autoComplete="email" required/></label>}
        {mode !== "reset" && <div className="password-field"><label>Password<input name="password" type={visiblePassword ? "text" : "password"} autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={mode === "login" ? 1 : 8} required/></label><button type="button" aria-pressed={visiblePassword} onClick={() => setVisiblePassword(!visiblePassword)}>{visiblePassword ? "Hide" : "Show"} password</button></div>}
        {mode === "signup" && <label>Confirm password<input name="confirm" type="password" autoComplete="new-password" required/></label>}
        <button className="primary" disabled={busy}>{busy ? "Signing in..." : mode === "login" ? "Sign in" : title}</button>
      </form>}
      {auth && !email && !verificationSent && <div className="row account-links">{mode !== "login" && <button onClick={() => setMode("login")}>Sign in</button>}{mode !== "signup" && <button onClick={() => setMode("signup")}>Create account</button>}{mode !== "reset" && <button onClick={() => setMode("reset")}>Forgot password</button>}</div>}
      {message && <p role={failure ? "alert" : "status"} className={failure ? "error" : "notice"}>{message}</p>}
      <Link href="/lab" className={auth ? "button" : "button primary"}>Continue as guest</Link>
    </section></main>
  </>;
}
