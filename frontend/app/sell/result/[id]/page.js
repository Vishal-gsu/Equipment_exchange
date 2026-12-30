"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "../../../../lib/api";

function resultCopy(report) {
  if (report.listed) return null;
  if (report.review_status === "refused") {
    return {
      title: "Not added to the directory",
      lead: `${report.equipment_name} is saved, but it cannot go into the directory.`,
    };
  }
  if (report.review_status === "held") {
    return {
      title: "Held back from the directory",
      lead: `${report.equipment_name} is saved, but it is not in the directory yet.`,
    };
  }
  return {
    title: "Waiting for review",
    lead: `${report.equipment_name} is saved. Matching starts after it is in the directory.`,
  };
}

export default function SellResultPage() {
  const params = useParams();
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!params.id) return;
    api(`/api/equipment/${params.id}/asks`).then(setReport).catch((reason) => setError(reason.message));
  }, [params.id]);

  if (error) return <p className="gate-error">{error}</p>;
  if (!report) return <p className="gate-quiet">Checking who needs these parts…</p>;

  const parts = report.part_names.length ? report.part_names.join(", ") : "the parts you offered";
  const waiting = resultCopy(report);

  return (
    <>
      <p className="gate-links"><Link href="/profile">Your profile</Link></p>
      {waiting && (
        <>
          <h1>{waiting.title}</h1>
          <p className="gate-lead">{waiting.lead}</p>
          {report.review_note && <p>{report.review_note}</p>}
        </>
      )}
      {report.listed && (
        <>
          <h1>{report.available ? "Available" : "Not available"}</h1>
          <p className="gate-lead">
            {report.equipment_name}, {report.original_brand} {report.original_model}. Checked {parts}.
            {report.available
              ? " These institutes are asking for a matching spare."
              : " No other institute is asking for these parts yet."}
          </p>
        </>
      )}
      <p className="gate-quiet">A match is the same catalog instrument and the same catalog spare. It does not certify fit or safety.</p>
      <div className="gate-cards">
        {report.asks.map((ask) => (
          <article className="gate-card" key={ask.id}>
            <p className="gate-kicker">{ask.institution_name}</p>
            <h3>{ask.part_name}</h3>
            <p>{ask.equipment_name}</p>
            <p>{ask.original_brand} {ask.original_model}</p>
          </article>
        ))}
      </div>
    </>
  );
}
