"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import DevBench from "../../components/DevBench";
import FieldLabel from "../../components/FieldLabel";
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
  const [phone, setPhone] = useState("");
  const [remember, setRemember] = useState(false);
  const [channels, setChannels] = useState({ email: false, phone: false, forgot: false });
  const [pendingOtp, setPendingOtp] = useState(false);
  const [codes, setCodes] = useState({ email: "", phone: "" });
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    api("/api/me").then((data) => {
      if (data.actor) router.replace("/home");
    }).catch(() => {});
    api("/api/auth/channels").then(setChannels).catch(() => {});
  }, [router]);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      clearDevActor();
      const saved = await api("/api/auth/login", { method: "POST", json: { email, password, remember } });
      if (saved.pending) {
        setPhone(saved.phone || "");
        setRemember(Boolean(saved.remember));
        setPendingOtp(true);
        setPending(false);
        return;
      }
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
              <p className="gate-quiet">
                If your institute is already on RePair and you do not have an account yet, the institute admin must invite you. Open the join link they send. Register is only for a new institute.
              </p>
              <ol className="gate-steps">
                {steps.map(([number, text]) => (
                  <li key={number}><span>{number}</span>{text}</li>
                ))}
              </ol>
            </div>
            {!pendingOtp ? (
            <form className="gate-form" onSubmit={submit}>
              {error && <p className="gate-error" role="alert">{error}</p>}
              <FieldLabel htmlFor="email" required>Email</FieldLabel>
              <input id="email" name="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="username" />
              <FieldLabel htmlFor="password" required>Password</FieldLabel>
              <input id="password" name="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="current-password" />
              <label className="gate-check">
                <input type="checkbox" checked={remember} onChange={(event) => setRemember(event.target.checked)} />
                Remember this device
              </label>
              <button className="gate-solid" type="submit" disabled={pending}>{pending ? "Signing in…" : "Sign in"}</button>
              {channels.forgot && <p className="gate-quiet"><Link href="/forgot">Forgot password</Link></p>}
              <p className="gate-quiet">Opening a new institute? <Link href="/register">Register</Link></p>
              <p className="gate-quiet">Already invited? Use the join link from your institute admin.</p>
            </form>
            ) : (
            <form className="gate-form" onSubmit={async (event) => {
              event.preventDefault();
              setError("");
              setPending(true);
              try {
                await api("/api/auth/login/verify", { method: "POST", json: { purpose: "login", email, phone, codes, remember } });
                notifyActor();
                router.push("/home");
              } catch (reason) {
                setError(reason.message);
                setPending(false);
              }
            }}>
              {error && <p className="gate-error" role="alert">{error}</p>}
              {channels.email && (
                <>
                  <FieldLabel htmlFor="email-code" required>Email code</FieldLabel>
                  <input id="email-code" value={codes.email} onChange={(event) => setCodes({ ...codes, email: event.target.value })} required />
                </>
              )}
              {channels.phone && (
                <>
                  <FieldLabel htmlFor="phone-code" required>Phone code</FieldLabel>
                  <input id="phone-code" value={codes.phone} onChange={(event) => setCodes({ ...codes, phone: event.target.value })} required />
                </>
              )}
              <button className="gate-solid" type="submit" disabled={pending}>{pending ? "Checking…" : "Confirm the code"}</button>
            </form>
            )}
          </section>
        </div>
        <GateFooter />
      </GateFrame>
      <DevBench />
    </div>
  );
}
