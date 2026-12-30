"use client";

import { useEffect, useState } from "react";
import { DirectoryPager } from "../../components/DirectoryCards";
import { api } from "../../lib/api";

const PAGE_SIZE = 9;

export default function OperatorPage() {
  const [rows, setRows] = useState(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");
  const [reason, setReason] = useState("");

  function load() {
    api("/api/operator/listings").then(setRows).catch((reason) => setError(reason.message));
  }

  useEffect(load, []);

  async function act(id, action) {
    setError("");
    try {
      await api(`/api/operator/listings/${id}/${action}`, { method: "POST", json: { reason } });
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (error && !rows) return <p className="gate-error">{error}</p>;
  if (!rows) return <p className="gate-quiet">Loading…</p>;

  return (
    <>
      <h1>Portal listings</h1>
      <p className="gate-lead">Every institute’s listings. Hold, remove, or restore one. An institute admin still manages only that institute.</p>
      {error && <p className="gate-error">{error}</p>}
      <label htmlFor="reason">Reason</label>
      <input id="reason" value={reason} onChange={(event) => setReason(event.target.value)} />
      <div className="gate-cards">
        {rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map((row) => (
          <article key={row.id} className="gate-card">
            <p className="gate-kicker">{row.institution_name} · {row.review_status}</p>
            <h3>{row.equipment_name}</h3>
            <p>{row.original_brand} {row.original_model}</p>
            {row.review_note && <p className="gate-quiet">{row.review_note}</p>}
            <div className="gate-row-actions">
              <button className="gate-solid" type="button" onClick={() => act(row.id, "allow")}>Allow</button>
              <button className="gate-line" type="button" onClick={() => act(row.id, "hold")}>Hold</button>
              <button className="gate-line gate-line-danger" type="button" onClick={() => act(row.id, "remove")}>Remove</button>
              <button className="gate-line" type="button" onClick={() => act(row.id, "restore")}>Restore</button>
            </div>
          </article>
        ))}
      </div>
      <DirectoryPager page={page} total={rows.length} pageSize={PAGE_SIZE} onPage={setPage} />
    </>
  );
}
