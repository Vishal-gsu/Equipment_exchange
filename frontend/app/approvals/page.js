"use client";

import { useEffect, useState } from "react";
import { IconEmpty } from "../../components/BrandSvg";
import { DirectoryPager } from "../../components/DirectoryCards";
import { api, fileUrl } from "../../lib/api";

const PAGE_SIZE = 9;

export default function ApprovalsPage() {
  const [rows, setRows] = useState(null);
  const [page, setPage] = useState(1);
  const [notes, setNotes] = useState({});
  const [error, setError] = useState("");

  function load() {
    api("/api/approvals").then(setRows).catch((reason) => setError(reason.message));
  }
  useEffect(load, []);

  async function decide(id, decision) {
    setError("");
    try {
      await api(`/api/inquiries/${id}/decide`, { method: "POST", json: { decision, note: notes[id] || "" } });
      load();
    } catch (reason) {
      setError(reason.message);
    }
  }

  if (error && !rows) return <p className="gate-error">{error}</p>;
  if (!rows) return <p className="gate-quiet">Loading…</p>;

  return (
    <>
      <p className="gate-kicker">Incoming spares</p>
      <h1>Approvals</h1>
      <p className="gate-lead">Spares other institutes have asked from you. Accepting is permission to share contact. It is not a completed transfer. Handover confirms the transfer. Accepting does not certify that the part fits.</p>
      {error && <p className="gate-error">{error}</p>}
      {rows.length === 0 ? (
        <div className="gate-empty">
          <IconEmpty size={36} />
          <p className="gate-quiet">Nothing is waiting.</p>
        </div>
      ) : (
        <>
        <div className="gate-cards">
          {rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map((row) => (
            <article key={row.id} className="gate-card">
              {row.image_id && <img className="gate-shot" src={fileUrl(row.image_id)} alt={row.equipment_name} />}
              <p className="gate-kicker">{row.code} · {row.label}</p>
              <h3>{row.spare_part_name}</h3>
              <p>Your instrument: {row.equipment_name} · serial {row.serial_number}</p>
              <p>Asked by {row.requester_institution} for their {row.own_equipment_name}</p>
              <p>Their note: {row.request_note}</p>
              {row.decision_note && <p>Reply: {row.decision_note}</p>}
              {row.contact.length > 0 && (
                <p className="gate-notice">
                  {row.handover === "handed_over" ? "Contact shared. Handover confirmed" : "Contact permission, not a completed transfer"}
                  : {row.contact.map((person) => `${person.display_name} · ${person.email} · ${person.phone}`).join("; ")}
                </p>
              )}
              {row.handover === "unconfirmed" && <p className="gate-quiet">Handover is not confirmed. Confirm handover when the part is given.</p>}
              {row.handover === "handed_over" && <p className="gate-quiet">Handover confirmed. This spare is no longer offered.</p>}
              {row.status === "expired" && <p className="gate-quiet">This request expired after 14 days with no reply.</p>}
              {row.can_hand_over && (
                <div className="gate-row-actions">
                  <button className="gate-solid" type="button" onClick={async () => {
                    setError("");
                    try {
                      await api(`/api/inquiries/${row.id}/handover`, { method: "POST" });
                      load();
                    } catch (reason) {
                      setError(reason.message);
                    }
                  }}>Part handed over</button>
                </div>
              )}
              {row.can_decide && (
                <div className="gate-row-actions">
                  <input
                    aria-label="Note if you refuse"
                    placeholder="Note if you refuse"
                    value={notes[row.id] || ""}
                    onChange={(event) => setNotes({ ...notes, [row.id]: event.target.value })}
                  />
                  <button className="gate-solid" type="button" onClick={() => decide(row.id, "approved")}>
                    Accept
                  </button>
                  <button className="gate-line gate-line-danger" type="button" onClick={() => decide(row.id, "refused")}>
                    Refuse
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
        <DirectoryPager page={page} total={rows.length} pageSize={PAGE_SIZE} onPage={setPage} />
        </>
      )}
    </>
  );
}
