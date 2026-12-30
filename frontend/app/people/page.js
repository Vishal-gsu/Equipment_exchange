"use client";

import { useEffect, useState } from "react";
import FieldLabel from "../../components/FieldLabel";
import { api, appBase } from "../../lib/api";

export default function PeoplePage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [invite, setInvite] = useState({ display_name: "", email: "", phone: "" });
  const [joinPath, setJoinPath] = useState("");

  function load() {
    api("/api/people").then(setData).catch((reason) => setError(reason.message));
  }
  useEffect(load, []);

  async function change(userId, role, assign) {
    setError("");
    setNotice("");
    try {
      await api(assign ? "/api/people/assign" : "/api/people/withdraw", {
        method: "POST",
        json: { user_id: userId, role_code: role },
      });
      setNotice(assign ? "Duty saved." : "Duty removed.");
      load();
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function setActive(userId, active) {
    setError("");
    setNotice("");
    try {
      await api("/api/people/active", { method: "POST", json: { user_id: userId, active } });
      setNotice(active ? "Account enabled." : "Account disabled.");
      load();
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function sendInvite(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setJoinPath("");
    try {
      const saved = await api("/api/people/invites", { method: "POST", json: invite });
      setJoinPath(`${window.location.origin}${appBase()}${saved.join_path}`);
      setInvite({ display_name: "", email: "", phone: "" });
      setNotice("Invite created. Copy this link now. It is not shown again.");
    } catch (reason) {
      setError(reason.message);
    }
  }

  if (error && !data) return <p className="gate-error">{error}</p>;
  if (!data) return <p className="gate-quiet">Loading…</p>;

  return (
    <>
      <p className="gate-kicker">Institute roster</p>
      <h1>People</h1>
      <p className="gate-lead">
        {data.can_name_nodal
          ? "An institute admin names the nodal officer and custodians. A nodal officer can name and remove custodians only."
          : "You can name and remove custodians. Only the institute admin can name a nodal officer."}
      </p>
      <p className="gate-quiet">
        Colleagues join this institute only by invite. Registering the same institute name is refused. The invite link opens the join page once, for seven days.
      </p>
      {notice && <p className="gate-notice">{notice}</p>}
      {error && <p className="gate-error">{error}</p>}
      {data.can_name_nodal ? (
        <section className="gate-section">
          <h2>Invite a colleague</h2>
          <p className="gate-quiet">This is how a second person joins an institute that is already open. Create the invite, copy the join link, and send it to them. They set a password on that link. You name their duty after they join.</p>
          <form className="gate-form" style={{ marginTop: "0.9rem" }} onSubmit={sendInvite}>
            <div className="gate-fields">
              <div>
                <FieldLabel htmlFor="invite-name" required>Name</FieldLabel>
                <input id="invite-name" value={invite.display_name} onChange={(event) => setInvite({ ...invite, display_name: event.target.value })} required />
              </div>
              <div>
                <FieldLabel htmlFor="invite-email" required>Email</FieldLabel>
                <input id="invite-email" type="email" value={invite.email} onChange={(event) => setInvite({ ...invite, email: event.target.value })} required />
              </div>
            </div>
            <FieldLabel htmlFor="invite-phone">Phone</FieldLabel>
            <input id="invite-phone" value={invite.phone} onChange={(event) => setInvite({ ...invite, phone: event.target.value })} />
            <button className="gate-solid" type="submit">Create invite</button>
            {joinPath && (
              <>
                <FieldLabel htmlFor="invite-link">Invite link</FieldLabel>
                <input id="invite-link" readOnly value={joinPath} onFocus={(event) => event.target.select()} />
              </>
            )}
          </form>
        </section>
      ) : (
        <p className="gate-quiet">Only the institute admin can invite someone. Ask them to open People and send a join link.</p>
      )}
      <div className="gate-directory-grid">
        {data.people.map((person) => {
          const nodal = person.roles.includes("NODAL");
          const custodian = person.roles.includes("CUSTODIAN");
          const roleLabel = person.entity === "IN" ? "Institute admin" : person.roles.length ? person.roles.join(", ") : "No duty";
          return (
            <article key={person.user_id} className="gate-card">
              <div className="gate-badge-row" style={{ marginTop: 0, marginBottom: "0.35rem" }}>
                <span className="gate-badge">{roleLabel}</span>
                {!person.is_active && <span className="gate-badge gate-badge-accent">Disabled</span>}
              </div>
              <h3>{person.display_name}</h3>
              <p>{person.email}</p>
              <p>{person.phone}</p>
              <div className="gate-row-actions">
                {data.can_name_nodal && !person.roles.includes("IN") && (
                  <button
                    type="button"
                    className={nodal ? "gate-line gate-line-danger" : "gate-solid"}
                    onClick={() => change(person.user_id, "NODAL", !nodal)}
                  >
                    {nodal ? "Withdraw nodal" : "Name nodal"}
                  </button>
                )}
                {!person.roles.includes("IN") && (
                  <button
                    type="button"
                    className={custodian ? "gate-line gate-line-danger" : "gate-solid"}
                    onClick={() => change(person.user_id, "CUSTODIAN", !custodian)}
                  >
                    {custodian ? "Withdraw custodian" : "Name custodian"}
                  </button>
                )}
                {data.can_name_nodal && person.entity !== "IN" && (
                  <button
                    type="button"
                    className="gate-line gate-line-danger"
                    onClick={() => setActive(person.user_id, !person.is_active)}
                  >
                    {person.is_active ? "Disable account" : "Enable account"}
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </>
  );
}
