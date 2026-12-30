"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { IconEmpty } from "../../components/BrandSvg";
import { DirectoryPager } from "../../components/DirectoryCards";
import { api } from "../../lib/api";

const PAGE_SIZE = 9;

function orderCount(rows) {
  const waiting = rows.filter((row) => row.status === "institute" || row.status === "requested").length;
  const accepted = rows.filter((row) => row.status === "approved").length;
  const refused = rows.filter((row) => row.status === "refused" || row.status === "home_refused").length;
  return `${waiting} waiting · ${accepted} accepted · ${refused} refused`;
}

export default function RequestsPage() {
  const router = useRouter();
  const [rows, setRows] = useState(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");

  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("request");
    if (id) router.replace(`/requests/${id}`);
  }, [router]);

  useEffect(() => {
    api("/api/requests").then(setRows).catch((reason) => setError(reason.message));
  }, []);

  if (error && !rows) return <p className="gate-error">{error}</p>;
  if (!rows) return <p className="gate-quiet">Loading…</p>;

  return (
    <>
      <p className="gate-kicker">Outgoing spares</p>
      <h1>Requests</h1>
      <p className="gate-lead">{orderCount(rows)}. Open a request to see the part, the bill or asset record, and the contact. Accepting shares contact. Handover confirms the transfer.</p>
      {error && <p className="gate-error">{error}</p>}
      {rows.length === 0 ? (
        <div className="gate-empty">
          <IconEmpty size={36} />
          <p className="gate-quiet">No requests yet.</p>
        </div>
      ) : (
        <>
          <div className="gate-cards">
            {rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map((row) => (
              <Link key={row.id} className="gate-card" href={`/requests/${row.id}`}>
                <p className="gate-kicker">{row.code} · {row.label}</p>
                <h3>{row.spare_part_name}</h3>
                <p>Your {row.own_equipment_name} · asked of {row.owner_name}</p>
                <p>{row.equipment_name} · {row.original_brand} {row.original_model}</p>
              </Link>
            ))}
          </div>
          <DirectoryPager page={page} total={rows.length} pageSize={PAGE_SIZE} onPage={setPage} />
        </>
      )}
    </>
  );
}
