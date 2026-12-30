"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { DeclarationCheck, PrivacyNotice } from "../../components/DeclarationFields";
import FieldLabel from "../../components/FieldLabel";
import { GateFooter, GateFrame, GateHeader } from "../../components/GateChrome";
import { api, clearDevActor, notifyActor } from "../../lib/api";
import { REGISTER_AUTHORITY, REGISTER_TERMS } from "../../lib/legalCopy";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({
    institute_name: "",
    address: "",
    city: "",
    state: "",
    display_name: "",
    position: "",
    email: "",
    phone: "",
    password: "",
    confirm: "",
    authority_declaration: false,
    terms_accepted: false,
  });
  const [inviteToken, setInviteToken] = useState("");
  const [assignedId, setAssignedId] = useState("");
  const [inviteReady, setInviteReady] = useState(false);
  const [channels, setChannels] = useState({ email: false, phone: false });
  const [pendingOtp, setPendingOtp] = useState(false);
  const [codes, setCodes] = useState({ email: "", phone: "" });
  const [error, setError] = useState("");
  const [instituteOpen, setInstituteOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [idCard, setIdCard] = useState(null);

  async function storeIdCard() {
    if (!idCard) throw new Error("Attach your institute ID card.");
    const body = new FormData();
    body.append("upload", idCard);
    await api("/api/me/id-card", { method: "POST", body });
  }

  useEffect(() => {
    api("/api/auth/channels").then(setChannels).catch(() => setChannels({ email: false, phone: false }));
    const token = new URLSearchParams(window.location.search).get("invite") || "";
    setInviteToken(token);
    if (!token) {
      setInviteReady(true);
      return;
    }
    api(`/api/auth/invite?token=${encodeURIComponent(token)}`)
      .then((prefill) => {
        setForm((current) => ({
          ...current,
          institute_name: prefill.institute_name || "",
          display_name: prefill.display_name || "",
          email: prefill.email || "",
        }));
        setAssignedId(prefill.user_id ? String(prefill.user_id) : "");
        setInviteReady(true);
      })
      .catch((reason) => {
        setError(reason.message);
        setInviteReady(true);
      });
  }, []);

  function set(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  const invited = Boolean(inviteToken && assignedId);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setInstituteOpen(false);
    if (form.password !== form.confirm) {
      setError("The two passwords do not match.");
      return;
    }
    if (!form.authority_declaration || !form.terms_accepted) {
      setError("Tick both required declarations before registering.");
      return;
    }
    if (!idCard) {
      setError("Attach your institute ID card.");
      return;
    }
    setPending(true);
    try {
      clearDevActor();
      const saved = await api("/api/auth/register", {
        method: "POST",
        json: {
          institute_name: form.institute_name,
          address: form.address,
          city: form.city,
          state: form.state,
          display_name: form.display_name,
          position: form.position,
          email: form.email,
          phone: form.phone,
          password: form.password,
          authority_declaration: form.authority_declaration,
          terms_accepted: form.terms_accepted,
          invite_token: inviteToken,
        },
      });
      if (saved.pending) {
        setPendingOtp(true);
        setPending(false);
        return;
      }
      await storeIdCard();
      notifyActor();
      router.push("/home");
    } catch (reason) {
      setError(reason.message);
      setInstituteOpen(/already registered/i.test(reason.message));
      setPending(false);
    }
  }

  async function verify(event) {
    event.preventDefault();
    setError("");
    setInstituteOpen(false);
    setPending(true);
    try {
      await api("/api/auth/register/verify", {
        method: "POST",
        json: { purpose: "register", email: form.email, phone: form.phone, codes },
      });
      await storeIdCard();
      notifyActor();
      router.push("/home");
    } catch (reason) {
      setError(reason.message);
      setInstituteOpen(/already registered/i.test(reason.message));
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
              <p className="gate-lead">
                {invited
                  ? channels.email || channels.phone
                    ? "This invite filled the institute, your name, and your ID. Finish the remaining fields. The account is created only after the code matches."
                    : "This invite filled the institute, your name, and your ID. Finish the remaining fields to create the account."
                  : channels.email || channels.phone
                    ? "Name the institute and your place there. The account is created only after the code matches."
                    : "Name the institute and your place there, then choose an email and a password."}
              </p>
              <p className="gate-quiet">
                {invited
                  ? "The invite only created the ID. Register still finishes the account."
                  : "You can register here. An invite is optional help when someone at the institute sends you a Register link."}
              </p>
            </div>
            {!inviteReady ? (
              <p className="gate-quiet">Opening the invite…</p>
            ) : !pendingOtp ? (
              <form className="gate-form" onSubmit={submit}>
                {error && <p className="gate-error" role="alert">{error}</p>}
                {instituteOpen && (
                  <p className="gate-notice">
                    Use a different institute name to open a new institute, or open Register from an invite if you have one.
                  </p>
                )}
                <FieldLabel htmlFor="institute" required>Institute name</FieldLabel>
                <input id="institute" value={form.institute_name} onChange={(event) => set("institute_name", event.target.value)} required readOnly={invited} autoComplete="organization" />
                {invited && (
                  <>
                    <FieldLabel htmlFor="assigned-id">Assigned ID</FieldLabel>
                    <input id="assigned-id" value={assignedId} readOnly />
                  </>
                )}
                {!invited && (
                  <>
                    <FieldLabel htmlFor="address" required>Institute address</FieldLabel>
                    <input id="address" value={form.address} onChange={(event) => set("address", event.target.value)} required />
                    <div className="gate-fields">
                      <div>
                        <FieldLabel htmlFor="city" required>City</FieldLabel>
                        <input id="city" value={form.city} onChange={(event) => set("city", event.target.value)} required />
                      </div>
                      <div>
                        <FieldLabel htmlFor="state" required>State</FieldLabel>
                        <input id="state" value={form.state} onChange={(event) => set("state", event.target.value)} required />
                      </div>
                    </div>
                  </>
                )}
                <FieldLabel htmlFor="person" required>Your name</FieldLabel>
                <input id="person" value={form.display_name} onChange={(event) => set("display_name", event.target.value)} required readOnly={invited} autoComplete="name" />
                <FieldLabel htmlFor="position" required>Your position at that institute</FieldLabel>
                <input id="position" value={form.position} onChange={(event) => set("position", event.target.value)} required />
                <FieldLabel htmlFor="email" required>Email</FieldLabel>
                <input id="email" type="email" value={form.email} onChange={(event) => set("email", event.target.value)} required readOnly={invited} autoComplete="email" />
                {channels.phone && (
                  <>
                    <FieldLabel htmlFor="phone" required>Phone</FieldLabel>
                    <input id="phone" value={form.phone} onChange={(event) => set("phone", event.target.value)} required autoComplete="tel" />
                  </>
                )}
                <FieldLabel htmlFor="password" required>Password</FieldLabel>
                <input id="password" type="password" value={form.password} onChange={(event) => set("password", event.target.value)} required autoComplete="new-password" />
                <p className="gate-quiet">10 to 128 characters, with a letter and a number.</p>
                <FieldLabel htmlFor="confirm" required>Repeat password</FieldLabel>
                <input id="confirm" type="password" value={form.confirm} onChange={(event) => set("confirm", event.target.value)} required autoComplete="new-password" />
                <FieldLabel htmlFor="id-card" required>Institute ID card</FieldLabel>
                <input
                  id="id-card"
                  type="file"
                  accept="image/jpeg,image/png,image/gif,image/webp,application/pdf"
                  onChange={(event) => setIdCard(event.target.files?.[0] || null)}
                  required
                />
                <p className="gate-quiet">A photograph or PDF of the ID card. It is stored with this account after the account is created.</p>
                {idCard && <p className="gate-quiet">{idCard.name}</p>}
                <DeclarationCheck id="authority" checked={form.authority_declaration} onChange={(value) => set("authority_declaration", value)}>
                  {REGISTER_AUTHORITY}
                </DeclarationCheck>
                <DeclarationCheck id="terms" checked={form.terms_accepted} onChange={(value) => set("terms_accepted", value)}>
                  {REGISTER_TERMS}
                </DeclarationCheck>
                <PrivacyNotice />
                <button className="gate-solid" type="submit" disabled={pending || (inviteToken && !assignedId)}>{pending ? "Creating…" : "Register"}</button>
                <p className="gate-quiet">Already registered? <Link href="/login">Sign in</Link></p>
              </form>
            ) : (
              <form className="gate-form" onSubmit={verify}>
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
    </div>
  );
}
