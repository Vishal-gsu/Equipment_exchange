"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import FieldLabel from "../../components/FieldLabel";
import { GateFooter, GateFrame, GateHeader } from "../../components/GateChrome";
import { api } from "../../lib/api";

export default function ForgotPage() {
  const router = useRouter();
  const [channels, setChannels] = useState(null);
  const [email, setEmail] = useState("");
  const [channel, setChannel] = useState("email");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    api("/api/auth/channels").then((data) => {
      setChannels(data);
      if (!data.forgot) router.replace("/login");
      else if (!data.email && data.phone) setChannel("phone");
    }).catch(() => router.replace("/login"));
  }, [router]);

  async function send(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      await api("/api/auth/forgot", { method: "POST", json: { email, channel } });
      setSent(true);
    } catch (reason) {
      setError(reason.message);
    } finally {
      setPending(false);
    }
  }

  async function reset(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      await api("/api/auth/reset", { method: "POST", json: { email, channel, code, password } });
      router.push("/login");
    } catch (reason) {
      setError(reason.message);
      setPending(false);
    }
  }

  if (!channels) return <p className="gate-quiet">Loading…</p>;

  return (
    <div className="gate gate-login">
      <GateFrame header={<GateHeader actionHref="/login" actionLabel="Sign in" />}>
        <div className="gate-login-wrap">
          <section className="gate-raised gate-login-card">
            <div>
              <p className="gate-kicker">Your account</p>
              <h1 className="gate-title">Forgot password</h1>
              <p className="gate-lead">Prove the code, then set a new password.</p>
            </div>
            {!sent ? (
              <form className="gate-form" onSubmit={send}>
                {error && <p className="gate-error" role="alert">{error}</p>}
                <FieldLabel htmlFor="email" required>Email</FieldLabel>
                <input id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
                {channels.email && channels.phone && (
                  <>
                    <FieldLabel htmlFor="channel" required>Send the code by</FieldLabel>
                    <select id="channel" value={channel} onChange={(event) => setChannel(event.target.value)}>
                      <option value="email">Email</option>
                      <option value="phone">Phone</option>
                    </select>
                  </>
                )}
                <button className="gate-solid" type="submit" disabled={pending}>{pending ? "Sending…" : "Send the code"}</button>
                <p className="gate-quiet"><Link href="/login">Back to sign in</Link></p>
              </form>
            ) : (
              <form className="gate-form" onSubmit={reset}>
                {error && <p className="gate-error" role="alert">{error}</p>}
                <FieldLabel htmlFor="code" required>Code</FieldLabel>
                <input id="code" value={code} onChange={(event) => setCode(event.target.value)} required />
                <FieldLabel htmlFor="password" required>New password</FieldLabel>
                <input id="password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required />
                <button className="gate-solid" type="submit" disabled={pending}>{pending ? "Saving…" : "Set the password"}</button>
              </form>
            )}
          </section>
        </div>
        <GateFooter />
      </GateFrame>
    </div>
  );
}
