"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { GateFooter, GateFrame, GateHeader } from "../../components/GateChrome";
import { api, clearDevActor, notifyActor } from "../../lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [institute, setInstitute] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (password !== confirm) {
      setError("The two passwords do not match.");
      return;
    }
    setPending(true);
    try {
      clearDevActor();
      await api("/api/auth/register", {
        method: "POST",
        json: { institute_name: institute, email, password },
      });
      notifyActor();
      router.push("/home");
    } catch (reason) {
      setError(reason.message);
      setPending(false);
    }
  }

  return (
    <div className="gate gate-login">
      <GateFrame header={<GateHeader actionHref="/login" actionLabel="Sign in" />}>
        <div className="gate-login-wrap">
          <section className="gate-raised gate-login-card">
            <div>
              <p className="gate-kicker">New account</p>
              <h1 className="gate-title">Register</h1>
              <p className="gate-lead">Name your institute, then choose an email and a password. After this you can list a spare or ask for one.</p>
            </div>
            <form className="gate-form" onSubmit={submit}>
              {error && <p className="gate-error" role="alert">{error}</p>}
              <label htmlFor="institute">Institute</label>
              <input id="institute" value={institute} onChange={(event) => setInstitute(event.target.value)} required autoComplete="organization" />
              <label htmlFor="email">Email</label>
              <input id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
              <label htmlFor="password">Password</label>
              <input id="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="new-password" />
              <p className="gate-quiet">10 to 128 characters, with a letter and a number.</p>
              <label htmlFor="confirm">Repeat password</label>
              <input id="confirm" type="password" value={confirm} onChange={(event) => setConfirm(event.target.value)} required autoComplete="new-password" />
              <button className="gate-solid" type="submit" disabled={pending}>{pending ? "Creating…" : "Register"}</button>
              <p className="gate-quiet">Already registered? <Link href="/login">Sign in</Link></p>
            </form>
          </section>
        </div>
        <GateFooter />
      </GateFrame>
    </div>
  );
}
