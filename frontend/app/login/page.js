"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import DevBench from "../../components/DevBench";
import { GateFooter, GateFrame, GateHeader } from "../../components/GateChrome";
import { api, clearDevActor, notifyActor } from "../../lib/api";

const steps = [
  ["1", "List your instrument"],
  ["2", "Find the same model"],
  ["3", "Request the part"],
];

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    api("/api/me").then((data) => {
      if (data.actor) router.replace("/home");
    }).catch(() => {});
  }, [router]);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      clearDevActor();
      await api("/api/auth/login", { method: "POST", json: { email, password } });
      notifyActor();
      router.push("/home");
    } catch (reason) {
      setError(reason.message);
      setPending(false);
    }
  }

  return (
    <div className="gate gate-login">
      <GateFrame header={<GateHeader actionHref="/" actionLabel="Home" />}>
        <div className="gate-login-wrap">
          <section className="gate-raised gate-login-card">
            <div>
              <p className="gate-kicker">Your account</p>
              <h1 className="gate-title">Sign in</h1>
              <p className="gate-lead">Use the email and password from your RePair account.</p>
              <ol className="gate-steps">
                {steps.map(([number, text]) => (
                  <li key={number}><span>{number}</span>{text}</li>
                ))}
              </ol>
            </div>
            <form className="gate-form" onSubmit={submit}>
              {error && <p className="gate-error" role="alert">{error}</p>}
              <label htmlFor="email">Email</label>
              <input id="email" name="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="username" />
              <label htmlFor="password">Password</label>
              <input id="password" name="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="current-password" />
              <button className="gate-solid" type="submit" disabled={pending}>{pending ? "Signing in…" : "Sign in"}</button>
              <p className="gate-quiet">New here? <Link href="/register">Register</Link></p>
            </form>
          </section>
        </div>
        <GateFooter />
      </GateFrame>
      <DevBench />
    </div>
  );
}
