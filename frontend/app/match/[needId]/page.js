"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { DirectoryPager, MatchOffer, requestCountLine } from "../../../components/DirectoryCards";
import { api } from "../../../lib/api";

const PAGE_SIZE = 9;

export default function MatchDetailPage() {
  const router = useRouter();
  const params = useParams();
  const needId = params.needId;
  const [need, setNeed] = useState(null);
  const [page, setPage] = useState(1);
  const [possiblePage, setPossiblePage] = useState(1);
  const [asking, setAsking] = useState(0);
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState("");

  function load() {
    if (!needId) return;
    api(`/api/matches/${needId}`).then(setNeed).catch((reason) => setError(reason.message));
  }

  useEffect(() => {
    load();
  }, [needId]);

  async function requestMatch(match) {
    setAsking(match.equipment_id);
    setError("");
    try {
      await api(`/api/directory/${match.equipment_id}/requests`, {
        method: "POST",
        json: {
          own_equipment_id: need.equipment_id,
          spare_part_name: match.part_name,
          note: need.note,
          need_id: need.id,
        },
      });
      load();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setAsking(0);
    }
  }

  async function chooseMatch(match) {
    setError("");
    try {
      await api(`/api/inquiries/${match.request_id}/choose`, { method: "POST" });
      router.push(`/requests/${match.request_id}`);
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function removeNeed() {
    setRemoving(true);
    setError("");
    try {
      await api(`/api/needs/${needId}/withdraw`, { method: "POST" });
      router.push("/match");
    } catch (reason) {
      setError(reason.message);
      setRemoving(false);
    }
  }

  const exact = need?.matches || [];
  const possible = need?.possible_matches || [];
  const requests = need?.requests || [];
  const accepted = requests.filter((row) => ["approved", "chosen", "handed_over"].includes(row.status));
  const otherRequests = requests.filter((row) => !["approved", "chosen", "handed_over"].includes(row.status));
  const heading = exact.length ? "Available" : possible.length ? "Possible matches" : "Not available";

  function requestBlock(row) {
    return (
      <article key={row.id} className="gate-card gate-need-request">
        <p className="gate-kicker">{row.code} · {row.label}</p>
        <h3>{row.owner_name}</h3>
        <p>{row.equipment_name}, {row.original_brand} {row.original_model}</p>
        {row.decision_note && <p>Reply: {row.decision_note}</p>}
        {row.contact?.length > 0 && (
          <div className="gate-need-contact">
            <p className="gate-quiet">Contact shared</p>
            {row.contact.map((person) => (
              <p key={person.email}>{person.display_name} · {person.email}{person.phone ? ` · ${person.phone}` : ""}</p>
            ))}
          </div>
        )}
        <p className="gate-row-actions">
          <Link className="gate-line" href={`/requests/${row.id}`}>Open this request</Link>
        </p>
      </article>
    );
  }

  function offerCard(match) {
    return (
      <MatchOffer
        key={`${match.source || "exact"}-${match.equipment_id}`}
        item={{
          ...match,
          need_id: need.id,
          own_equipment_id: need.equipment_id,
          note: need.note,
          can_choose: match.request_status === "approved",
        }}
        busy={asking === match.equipment_id}
        onRequest={requestMatch}
        onChoose={chooseMatch}
      />
    );
  }

  return (
    <>
      <p className="gate-links"><Link href="/match">All your matches</Link></p>
      {!need && !error && <p className="gate-quiet">Loading…</p>}
      {error && <p className="gate-error">{error}</p>}
      {need && (
        <>
          <h1>{need.part_name}</h1>
          <p className="gate-kicker">{heading}</p>
          <p className="gate-lead">
            {need.part_name} for {need.equipment_name}, {need.original_brand} {need.original_model}.
            {exact.length
              ? " Exact matches are the same catalog instrument and the same catalog part. Brand and model stay on the card for you to judge."
              : possible.length
                ? " No exact match yet. Possible matches below have the same spare name on a different instrument and need a technical check."
                : " No other institute has listed this spare yet. You will get a notice when one does."}
          </p>
          <p className="gate-quiet">A match does not certify fit or safety.</p>
          <div className="gate-need-kpis gate-need-kpis-wide">
            <span><strong>{need.institute_count ?? 0}</strong> institutes match</span>
            <span><strong>{need.request_sent ?? 0}</strong> requests sent</span>
            <span><strong>{need.request_accepted ?? 0}</strong> accepted</span>
          </div>
          <p className="gate-quiet">{requestCountLine(requests)}</p>
          <p className="gate-row-actions">
            <button className="gate-line gate-line-danger" type="button" disabled={removing} onClick={removeNeed}>
              Remove request
            </button>
          </p>
          {accepted.length > 0 && (
            <section className="gate-section">
              <h2>Accepted requests</h2>
              <div className="gate-cards">{accepted.map(requestBlock)}</div>
            </section>
          )}
          {otherRequests.length > 0 && (
            <section className="gate-section">
              <h2>Other requests</h2>
              <div className="gate-cards">{otherRequests.map(requestBlock)}</div>
            </section>
          )}
          {requests.length === 0 && <p className="gate-quiet">No contact request has been sent for this spare yet.</p>}
          {exact.length === 0 && possible.length === 0 && <p className="gate-quiet">Not available. The ask stays open.</p>}
          {exact.length > 0 && (
            <>
              <h2>Exact matches</h2>
              <p className="gate-quiet">Same catalog instrument and same catalog part.</p>
              <div className="gate-cards">
                {exact.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map(offerCard)}
              </div>
              <DirectoryPager page={page} total={exact.length} pageSize={PAGE_SIZE} onPage={setPage} />
            </>
          )}
          {possible.length > 0 && (
            <>
              <h2>Possible matches</h2>
              <p className="gate-quiet">Same spare name on a different instrument. Needs a technical check. Not an exact match.</p>
              <div className="gate-cards">
                {possible.slice((possiblePage - 1) * PAGE_SIZE, possiblePage * PAGE_SIZE).map(offerCard)}
              </div>
              <DirectoryPager page={possiblePage} total={possible.length} pageSize={PAGE_SIZE} onPage={setPossiblePage} />
            </>
          )}
        </>
      )}
    </>
  );
}
