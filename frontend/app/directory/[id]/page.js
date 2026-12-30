"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { CategoryArtwork, IconShield } from "../../../components/BrandSvg";
import FieldLabel from "../../../components/FieldLabel";
import { api, fileUrl } from "../../../lib/api";

export default function DirectoryItemPage() {
  const params = useParams();
  const [item, setItem] = useState(null);
  const [ownId, setOwnId] = useState("");
  const [spare, setSpare] = useState("");
  const [note, setNote] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/api/directory/${params.id}`).then((row) => {
      setItem(row);
      if (row.my_equipment[0]) setOwnId(String(row.my_equipment[0].id));
    }).catch((reason) => setError(reason.message));
  }, [params.id]);

  async function ask(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      const created = await api(`/api/directory/${params.id}/requests`, {
        method: "POST",
        json: { own_equipment_id: Number(ownId), spare_part_name: spare, note },
      });
      setMessage(created.status === "institute"
        ? `${created.code} is waiting for your institute.`
        : `${created.code} is with the other institute.`);
    } catch (reason) {
      setError(reason.message);
    }
  }

  if (error && !item) return <p className="gate-error">{error}</p>;
  if (!item) return <p className="gate-quiet">Loading…</p>;

  return (
    <section className="gate-section">
      <p className="gate-kicker">{item.institution_name}</p>
      <h1>{item.equipment_name}</h1>
      <div style={{ marginTop: "0.85rem" }}>
        {item.image_id ? (
          <img className="gate-shot gate-shot-detail" src={fileUrl(item.image_id)} alt={item.equipment_name} />
        ) : (
          <CategoryArtwork category={item.category_name} compact />
        )}
      </div>
      <p className="gate-lead">{item.original_brand} {item.original_model} {item.instrument_revision}</p>
      <div className="gate-badge-row">
        {item.parts.map((part, idx) => (
          <span key={`${part.part_name}-${idx}`} className="gate-badge">
            {part.part_name} ({part.condition_code}{part.offered && part.price_inr ? `, ₹${Number(part.price_inr).toLocaleString("en-IN")}` : ""})
          </span>
        ))}
      </div>
      <p className="gate-quiet" style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
        <IconShield size={15} />
        <span>A match says the instrument and the part look the same. It does not certify fit or safety.</span>
      </p>
      {item.my_equipment.length === 0 ? (
        <p className="gate-quiet">Record your instrument with <Link href="/buy">Buy spares</Link> before asking for a part.</p>
      ) : (
        <form className="gate-form" style={{ marginTop: "1rem" }} onSubmit={ask}>
          <h2>Ask for a spare</h2>
          {message && <p className="gate-notice">{message}</p>}
          {error && <p className="gate-error">{error}</p>}
          <FieldLabel htmlFor="own" required>Your instrument that needs it</FieldLabel>
          <select id="own" value={ownId} onChange={(event) => setOwnId(event.target.value)} required>
            {item.my_equipment.map((mine) => (
              <option key={mine.id} value={mine.id}>
                {mine.equipment_name} · {mine.original_model}{mine.private ? " · not listed" : ""}
              </option>
            ))}
          </select>
          <FieldLabel htmlFor="spare" required>Spare part</FieldLabel>
          <input id="spare" value={spare} onChange={(event) => setSpare(event.target.value)} required />
          <FieldLabel htmlFor="note" required>Note</FieldLabel>
          <textarea id="note" value={note} onChange={(event) => setNote(event.target.value)} required />
          <button className="gate-solid" type="submit">Request this spare</button>
        </form>
      )}
    </section>
  );
}
