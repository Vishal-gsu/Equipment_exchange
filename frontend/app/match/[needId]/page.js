"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { MatchOffer } from "../../../components/DirectoryCards";
import { api } from "../../../lib/api";

export default function MatchDetailPage() {
  const router = useRouter();
  const params = useParams();
  const needId = params.needId;
  const [need, setNeed] = useState(null);
  const [asking, setAsking] = useState(0);
  const [removing, setRemoving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!needId) return;
    api(`/api/matches/${needId}`).then(setNeed).catch((reason) => setError(reason.message));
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
        },
      });
      setNeed(await api(`/api/matches/${needId}`));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setAsking(0);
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

  return (
    <>
      <p className="gate-links"><Link href="/match">All your matches</Link></p>
      {!need && !error && <p className="gate-quiet">Loading…</p>}
      {error && <p className="gate-error">{error}</p>}
      {need && (
        <>
          <h1>{need.matches.length ? "Available" : "Not available"}</h1>
          <p className="gate-lead">
            {need.part_name} for {need.equipment_name}, {need.original_brand} {need.original_model}.
            {need.matches.length
              ? " Every other institute that listed this spare is below, with the price."
              : " No other institute has listed this spare yet. You will get a notice when one does."}
          </p>
          <p className="gate-quiet">A match does not certify fit or safety.</p>
          <p className="gate-row-actions">
            <button className="gate-line gate-line-danger" type="button" disabled={removing} onClick={removeNeed}>
              Remove request
            </button>
          </p>
          {need.matches.length === 0 && <p className="gate-quiet">Not available. The ask stays open.</p>}
          <div className="gate-cards">
            {need.matches.map((match) => (
              <MatchOffer
                key={match.equipment_id}
                item={{
                  ...match,
                  need_id: need.id,
                  own_equipment_id: need.equipment_id,
                  note: need.note,
                }}
                busy={asking === match.equipment_id}
                onRequest={requestMatch}
              />
            ))}
          </div>
        </>
      )}
    </>
  );
}
