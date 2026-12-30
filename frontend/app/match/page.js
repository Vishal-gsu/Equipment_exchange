"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { DirectoryPager, NeedCard } from "../../components/DirectoryCards";
import { api } from "../../lib/api";

const PAGE_SIZE = 9;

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
  const [page, setPage] = useState(1);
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
      <p className="gate-lead">Each card is an instrument you hold and the spare it needs. The card shows how many institutes match, how many requests were sent, and how many were accepted. Open a card to read the ongoing request.</p>
      <p className="gate-quiet">An exact match is the same catalog instrument and the same catalog part. A possible match needs a technical check. A match does not certify fit or safety.</p>
      {error && <p className="gate-error">{error}</p>}
      {board && board.length === 0 && (
        <p className="gate-quiet">You have no open spare yet. <Link href="/buy">Buy a spare</Link> and it shows here.</p>
      )}
      {board && board.length > 0 && (
        <>
          <div className="gate-cards">
            {board.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map((need) => (
              <NeedCard
                key={need.id}
                need={need}
                active={String(need.id) === focus}
                removing={removing === need.id}
                onRemove={removeNeed}
              />
            ))}
          </div>
          <DirectoryPager page={page} total={board.length} pageSize={PAGE_SIZE} onPage={setPage} />
        </>
      )}
    </>
  );
}
