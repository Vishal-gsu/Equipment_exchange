"use client";

import { useEffect, useState } from "react";
import { api } from "../../lib/api";

function money(value) {
  const amount = Number(value || 0);
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

function rate(value) {
  return value == null ? "No decision yet" : `${value}% accepted`;
}

function Bar({ label, value, max }) {
  const width = max > 0 ? Math.max(6, Math.round((value / max) * 100)) : 0;
  return (
    <div className="gate-kpi-bar">
      <div className="gate-kpi-bar-label">
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
      <div className="gate-kpi-track" aria-hidden="true">
        <span style={{ width: `${width}%` }} />
      </div>
    </div>
  );
}

export default function AdminPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/admin/summary").then(setData).catch((reason) => setError(reason.message));
  }, []);

  if (error) return <p className="gate-error">{error}</p>;
  if (!data) return <p className="gate-quiet">Loading…</p>;

  const own = data.institute;
  const exchange = data.exchange;
  const sentMax = Math.max(
    own.requests_sent.requested,
    own.requests_sent.waiting,
    own.requests_sent.accepted,
    own.requests_sent.chosen,
    own.requests_sent.refused,
    own.requests_sent.expired,
    own.requests_sent.handed_over,
    1,
  );
  const receivedMax = Math.max(
    own.requests_received.requested,
    own.requests_received.waiting,
    own.requests_received.accepted,
    own.requests_received.chosen,
    own.requests_received.refused,
    own.requests_received.expired,
    own.requests_received.handed_over,
    1,
  );
  const categoryMax = Math.max(1, ...data.by_category.map((row) => row.listed));

  return (
    <>
      <h1>Institute figures</h1>
      <p className="gate-lead">Counts for {data.institute_name}. Serial numbers and phone numbers stay off this page.</p>

      <section className="gate-section">
        <h2>Your institute</h2>
        <div className="gate-kpis">
          <article><strong>{own.listed_instruments}</strong><span>Listed instruments</span></article>
          <article><strong>{own.waiting_listings}</strong><span>Waiting to be listed</span></article>
          <article><strong>{own.offered_parts}</strong><span>Spare parts on offer</span></article>
          <article><strong>{money(own.listed_value_inr)}</strong><span>Listed spare value</span></article>
          <article><strong>{own.open_spare_asks}</strong><span>Open spare asks</span></article>
          <article><strong>{own.held_instruments}</strong><span>Instruments held for a spare</span></article>
          <article><strong>{own.people_active}</strong><span>People who can sign in</span></article>
          <article><strong>{own.people}</strong><span>People on the institute</span></article>
        </div>
      </section>

      <section className="gate-section">
        <h2>Requests you sent</h2>
        <p className="gate-quiet">{rate(own.requests_sent.acceptance_rate)}</p>
        <Bar label="Requested" value={own.requests_sent.requested} max={sentMax} />
        <Bar label="Waiting" value={own.requests_sent.waiting} max={sentMax} />
        <Bar label="Accepted" value={own.requests_sent.accepted} max={sentMax} />
        <Bar label="Chosen" value={own.requests_sent.chosen} max={sentMax} />
        <Bar label="Refused" value={own.requests_sent.refused} max={sentMax} />
        <Bar label="Expired" value={own.requests_sent.expired} max={sentMax} />
        <Bar label="Handed over" value={own.requests_sent.handed_over} max={sentMax} />
      </section>

      <section className="gate-section">
        <h2>Requests other institutes sent you</h2>
        <p className="gate-quiet">{rate(own.requests_received.acceptance_rate)}</p>
        <Bar label="Requested" value={own.requests_received.requested} max={receivedMax} />
        <Bar label="Waiting" value={own.requests_received.waiting} max={receivedMax} />
        <Bar label="Accepted" value={own.requests_received.accepted} max={receivedMax} />
        <Bar label="Chosen" value={own.requests_received.chosen} max={receivedMax} />
        <Bar label="Refused" value={own.requests_received.refused} max={receivedMax} />
        <Bar label="Expired" value={own.requests_received.expired} max={receivedMax} />
        <Bar label="Handed over" value={own.requests_received.handed_over} max={receivedMax} />
      </section>

      <section className="gate-section">
        <h2>Listed instruments by category</h2>
        {data.by_category.length === 0 && <p className="gate-quiet">Nothing is listed yet.</p>}
        {data.by_category.map((row) => (
          <Bar key={row.name} label={`${row.name} · ${row.open_asks} open asks`} value={row.listed} max={categoryMax} />
        ))}
      </section>

      <section className="gate-section">
        <h2>Spares this institute is asking for</h2>
        {data.parts_asked.length === 0 && <p className="gate-quiet">No open spare ask.</p>}
        {data.parts_asked.map((row) => (
          <p key={row.part_name} className="gate-kpi-part"><strong>{row.part_name}</strong><span>{row.asks}</span></p>
        ))}
      </section>

      <section className="gate-section">
        <h2>The exchange</h2>
        <p className="gate-quiet">Totals across institutes. These are counts only.</p>
        <div className="gate-kpis">
          <article><strong>{exchange.institutes}</strong><span>Institutes</span></article>
          <article><strong>{exchange.listed_instruments}</strong><span>Listed instruments</span></article>
          <article><strong>{exchange.open_spare_asks}</strong><span>Open spare asks</span></article>
          <article><strong>{exchange.requests_requested}</strong><span>Requests</span></article>
          <article><strong>{exchange.requests_waiting}</strong><span>Requests waiting</span></article>
          <article><strong>{exchange.requests_accepted}</strong><span>Requests accepted</span></article>
          <article><strong>{exchange.requests_chosen}</strong><span>Requests chosen</span></article>
          <article><strong>{exchange.requests_refused}</strong><span>Requests refused</span></article>
          <article><strong>{exchange.requests_expired}</strong><span>Requests expired</span></article>
          <article><strong>{exchange.requests_handed_over}</strong><span>Requests handed over</span></article>
        </div>
      </section>
    </>
  );
}
