"use client";

import { useEffect, useState } from "react";
import EquipmentForm from "../../components/EquipmentForm";
import { api } from "../../lib/api";

export default function SellPage() {
  const [actor, setActor] = useState(undefined);

  useEffect(() => {
    api("/api/me").then((data) => setActor(data.actor)).catch(() => setActor(null));
  }, []);

  if (actor === undefined) return <p className="gate-quiet">Loading…</p>;
  if (!actor?.roles?.length) {
    return (
      <>
        <h1>Sell spares</h1>
        <p className="gate-lead">You do not have a duty yet, so this page stays closed until an institute admin names you nodal officer or custodian.</p>
      </>
    );
  }

  return (
    <>
      <h1>Sell spares</h1>
      <p className="gate-lead">First record the instrument. A name already on this portal goes straight to its spare parts. A new name is checked once, and stopped here if it does not belong. Then tick the parts, and add a photograph or PDF if you have one.</p>
      <EquipmentForm />
    </>
  );
}
