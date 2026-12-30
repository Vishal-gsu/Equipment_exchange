"use client";

import EquipmentForm from "../../components/EquipmentForm";

export default function SellPage() {
  return (
    <>
      <h1>Sell spares</h1>
      <p className="gate-lead">First record the instrument. A name already on this portal goes straight to its spare parts. A new name is checked once, and stopped here if it does not belong. Then tick the parts, and add a photograph or PDF if you have one.</p>
      <EquipmentForm />
    </>
  );
}
