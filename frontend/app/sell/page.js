"use client";

import Link from "next/link";
import EquipmentForm from "../../components/EquipmentForm";

export default function SellPage() {
  return (
    <>
      <h1>Sell spares</h1>
      <p className="gate-lead">Record an instrument you can offer parts from. Mark each part you can let another institute ask for. Saving lists it when you are able to. Otherwise it waits on your profile.</p>
      <p className="gate-quiet"><Link href="/catalog">Category, instrument, and spare parts</Link> come from the catalog.</p>
      <EquipmentForm />
    </>
  );
}
