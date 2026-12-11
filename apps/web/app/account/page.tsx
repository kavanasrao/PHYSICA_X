"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { auth } from "../client";
import Theme from "../theme";

export default function Account() {
  const [email, setEmail] = useState("");
  const [mode, setMode] = useState("login");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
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
      setMessage("The passwords must match."); return;
    }
    setBusy(true);
    setMessage("");
    try {
      const redirect = window.location.origin + "/account";
      if (mode === "signup") {
        const { data, error } = await auth.auth.signUp({ email: address, password,
          options: { emailRedirectTo: redirect, data: { display_name: form.get("name") } } });
        if (error) throw error;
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
    } catch (error) { setMessage(error instanceof Error ? error.message : "Authentication request failed."); }
    finally { setBusy(false); }
  }
  const title = ({ login: "Sign in", signup: "Create account", reset: "Request password reset", update: "Set new password" } as Record<string,string>)[mode];
  return <>
    <header><Link className="brand" href="/">PHYSICA–X</Link><nav><Link href="/lab">Laboratory</Link><Theme /></nav></header>
    <main className="account"><section className="panel stack">
      <h1>{email && mode !== "update" ? "Account" : title}</h1>
      {!auth ? <p>Account access requires a configured Supabase project. The laboratory is available for guest analysis.</p>
      : email && mode !== "update" ? <><p>Signed in as {email}</p><Link href="/lab">Open Laboratory</Link><button onClick={async () => {
        if (!auth) return;
        const { error } = await auth.auth.signOut();
        setMessage(error?.message ?? "Signed out.");
      }}>Sign out</button></>
      : <form className="stack" onSubmit={submit} key={mode}>
        {mode === "signup" && <label>Name<input name="name" autoComplete="name" required maxLength={100}/></label>}
        {mode !== "update" && <label>Email<input name="email" type="email" autoComplete="email" required/></label>}
        {mode !== "reset" && <label>Password<input name="password" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={mode === "login" ? 1 : 8} required/></label>}
        {mode === "signup" && <label>Confirm password<input name="confirm" type="password" autoComplete="new-password" required/></label>}
        <button className="primary" disabled={busy}>{title}</button>
      </form>}
      {auth && !email && <div className="row">{mode !== "login" && <button onClick={() => setMode("login")}>Sign in</button>}{mode !== "signup" && <button onClick={() => setMode("signup")}>Create account</button>}{mode !== "reset" && <button onClick={() => setMode("reset")}>Forgot password</button>}</div>}
      <div role="status">{message}</div>
    </section></main>
  </>;
}
