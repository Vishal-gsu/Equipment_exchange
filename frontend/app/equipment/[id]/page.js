"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import EquipmentForm from "../../../components/EquipmentForm";
import { api } from "../../../lib/api";

export default function EditEquipmentPage() {
  const params = useParams();
  const [item, setItem] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/api/equipment/${params.id}`).then(setItem).catch((reason) => setError(reason.message));
  }, [params.id]);

  if (error) return <p className="gate-error">{error}</p>;
  if (!item) return <p className="gate-quiet">Loading…</p>;
  return (
    <>
      <h1>Edit {item.equipment_name}</h1>
      <EquipmentForm initial={{ ...item, listing_reason: item.operational_status === "condemned" ? "retired" : "down_parts", parts: item.parts.length ? item.parts : [{ part_name: "", condition_code: "working", offered: false, offer_kind: "" }] }} equipmentId={item.id} />
    </>
  );
}
