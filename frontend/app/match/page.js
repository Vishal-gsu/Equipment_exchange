"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { NeedCard } from "../../components/DirectoryCards";
import { api } from "../../lib/api";

export default function MatchPage() {
  return (
    <Suspense fallback={<p className="gate-quiet">Loading…</p>}>
      <MatchBoard />
    </Suspense>
  );
}

function MatchBoard() {
  const focus = useSearchParams().get("need");
  const [board, setBoard] = useState(null);
  const [removing, setRemoving] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/matches").then(setBoard).catch((reason) => setError(reason.message));
  }, []);

  async function removeNeed(need) {
    setRemoving(need.id);
    setError("");
    try {
      await api(`/api/needs/${need.id}/withdraw`, { method: "POST" });
      setBoard(await api("/api/matches"));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setRemoving(0);
    }
  }

  return (
    <>
      <h1>Matches</h1>
      <p className="gate-lead">Each card is an instrument you hold and the spare it needs. Open a card to see every institute that listed that spare, with the price.</p>
      <p className="gate-quiet">A match does not certify fit or safety. Remove a request when it is accepted, refused, or no longer needed.</p>
      {error && <p className="gate-error">{error}</p>}
      {board && board.length === 0 && (
        <p className="gate-quiet">You have no open spare yet. <Link href="/buy">Buy a spare</Link> and it shows here.</p>
      )}
      {board && board.length > 0 && (
        <div className="gate-cards">
          {board.map((need) => (
            <NeedCard
              key={need.id}
              need={need}
              active={String(need.id) === focus}
              removing={removing === need.id}
              onRemove={removeNeed}
            />
          ))}
        </div>
      )}
    </>
  );
}
