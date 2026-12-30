"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api, fileUrl } from "../../../lib/api";

export default function RequestDetailPage() {
  const router = useRouter();
  const params = useParams();
  const requestId = params.id;
  const [row, setRow] = useState(null);
  const [notes, setNotes] = useState("");
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!requestId) return;
    api(`/api/requests/${requestId}`).then(setRow).catch((reason) => setError(reason.message));
  }, [requestId]);

  async function release(send) {
    setError("");
    try {
      await api(`/api/inquiries/${requestId}/release`, { method: "POST", json: { send, note: notes } });
      setRow(await api(`/api/requests/${requestId}`));
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function removeRequest() {
    setRemoving(true);
    setError("");
    try {
      await api(`/api/inquiries/${requestId}/remove`, { method: "POST" });
      router.push("/profile");
    } catch (reason) {
      setError(reason.message);
      setRemoving(false);
    }
  }

  return (
    <>
      <p className="gate-links"><Link href="/profile">Profile</Link></p>
      {!row && !error && <p className="gate-quiet">Loading…</p>}
      {error && <p className="gate-error">{error}</p>}
      {row && (
        <>
          <p className="gate-kicker">{row.code} · {row.label}</p>
          <h1>{row.spare_part_name}</h1>
          <p className="gate-lead">
            Asked for your {row.own_equipment_name}
            {row.own_model ? `, ${row.own_model}` : ""}.
            The other instrument is {row.equipment_name}, {row.original_brand} {row.original_model}, at {row.owner_name}.
          </p>
          <p>Your note: {row.request_note}</p>
          {row.decision_note && <p>Reply: {row.decision_note}</p>}
          {row.serial_number && <p>Their serial: {row.serial_number}</p>}
          {row.pdf_id ? (
            <p><a href={fileUrl(row.pdf_id)}>Bill or asset record: {row.pdf_name || "Open the document"}</a></p>
          ) : (
            <p className="gate-quiet">The bill or asset record stays at the holding institute.</p>
          )}
          {row.handover === "unconfirmed" && <p className="gate-quiet">Contact is shared. Handover is not confirmed, so this is not a completed transfer.</p>}
          {row.handover === "handed_over" && <p className="gate-quiet">The holding institute confirmed handover. That confirmation is the completed transfer.</p>}
          {row.status === "expired" && <p className="gate-quiet">This request expired after 14 days with no reply. You can ask again from Matches or the directory listing.</p>}
          {row.contact.length > 0 ? (
            <section className="gate-section">
              <h2>Contact</h2>
              <p className="gate-quiet">
                {row.handover === "handed_over"
                  ? "These details were shared as contact permission. Handover is the completed transfer."
                  : "These details are shared as contact permission. They do not mean the part has been transferred."}
              </p>
              <div className="gate-cards">
                {row.contact.map((person) => (
                  <article key={person.email} className="gate-card">
                    <h3>{person.display_name}</h3>
                    <p>{person.email}</p>
                    <p>{person.phone}</p>
                  </article>
                ))}
              </div>
            </section>
          ) : row.status === "expired" ? null : (
            <p className="gate-quiet">Contact is shared after this request is accepted. That sharing is permission to get in touch, not a completed transfer.</p>
          )}
          {row.can_release && (
            <div className="gate-row-actions">
              <input
                aria-label="Note if you refuse"
                placeholder="Note if you refuse"
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
              />
              <button className="gate-solid" type="button" onClick={() => release(true)}>
                Send to the other institute
              </button>
              <button className="gate-line gate-line-danger" type="button" onClick={() => release(false)}>
                Refuse
              </button>
            </div>
          )}
          {row.can_choose && (
            <p className="gate-row-actions">
              <button className="gate-solid" type="button" onClick={async () => {
                setError("");
                try {
                  await api(`/api/inquiries/${requestId}/choose`, { method: "POST" });
                  setRow(await api(`/api/requests/${requestId}`));
                } catch (reason) {
                  setError(reason.message);
                }
              }}>We will take this part</button>
            </p>
          )}
          {row.can_hand_over && (
            <p className="gate-row-actions">
              <button className="gate-solid" type="button" onClick={async () => {
                setError("");
                try {
                  await api(`/api/inquiries/${requestId}/handover`, { method: "POST" });
                  setRow(await api(`/api/requests/${requestId}`));
                } catch (reason) {
                  setError(reason.message);
                }
              }}>Part handed over</button>
            </p>
          )}
          <p className="gate-row-actions">
            <button className="gate-line gate-line-danger" type="button" disabled={removing} onClick={removeRequest}>
              Remove request
            </button>
          </p>
        </>
      )}
    </>
  );
}
