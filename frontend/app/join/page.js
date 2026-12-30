"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import FieldLabel from "../../components/FieldLabel";
import { api, clearDevActor, notifyActor } from "../../lib/api";

export default function JoinPage() {
  const router = useRouter();
  const [token, setToken] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    setToken(new URLSearchParams(window.location.search).get("token") || "");
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (password !== confirm) {
      setError("The two passwords do not match.");
      return;
    }
    try {
      clearDevActor();
      await api("/api/auth/accept-invite", { method: "POST", json: { token, password } });
      notifyActor();
      router.push("/home");
    } catch (reason) {
      setError(reason.message);
    }
  }

  return (
    <div className="gate-login-wrap">
      <section className="gate-raised gate-login-card">
        <div>
          <p className="gate-kicker">Institute invite</p>
          <h1 className="gate-title">Join your institute</h1>
          <p className="gate-lead">Your institute admin invited you to an institute that is already open. Choose a password. Then you can use RePair.</p>
        </div>
        <form className="gate-form" onSubmit={submit}>
          {error && <p className="gate-error" role="alert">{error}</p>}
          {!token && <p className="gate-error">This invite link is missing its token. Ask your institute admin for a new invite from People.</p>}
          <FieldLabel htmlFor="join-password" required>Password</FieldLabel>
          <input id="join-password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="new-password" />
          <FieldLabel htmlFor="join-confirm" required>Repeat password</FieldLabel>
          <input id="join-confirm" type="password" value={confirm} onChange={(event) => setConfirm(event.target.value)} required autoComplete="new-password" />
          <button className="gate-solid" type="submit" disabled={!token}>Join</button>
          <p className="gate-quiet">Already have an account? <Link href="/login">Sign in</Link></p>
        </form>
      </section>
    </div>
  );
}
