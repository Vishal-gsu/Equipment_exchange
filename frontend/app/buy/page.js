"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import InstrumentField from "../../components/InstrumentField";
import PartAssist from "../../components/PartAssist";
import { api } from "../../lib/api";

const EMPTY = {
  category_id: "",
  catalog_model_id: "",
  catalog_part_id: "",
  equipment_name: "",
  original_brand: "",
  original_model: "",
  instrument_revision: "",
  serial_number: "",
  local_asset_number: "",
  operational_status: "operational",
  working_condition: "partially_working",
  part_name: "",
  note: "",
  notify: true,
};

export default function BuyPage() {
  const router = useRouter();
  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [catalogParts, setCatalogParts] = useState([]);

  useEffect(() => {
    api("/api/categories").then(setCategories).catch((reason) => setError(reason.message));
  }, []);

  function set(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function save(event) {
    event.preventDefault();
    setError("");
    try {
      const result = await api("/api/needs", {
        method: "POST",
        json: {
          ...form,
          category_id: Number(form.category_id),
          catalog_model_id: form.catalog_model_id ? Number(form.catalog_model_id) : null,
          catalog_part_id: form.catalog_part_id && form.catalog_part_id !== "other" ? Number(form.catalog_part_id) : null,
        },
      });
      router.push(`/match/${result.id}`);
    } catch (reason) {
      setError(reason.message);
    }
  }

  return (
    <>
      <h1>Buy spares</h1>
      <p className="gate-lead">Record the instrument you have, and the one part it needs. Saving keeps it with your request. It is not listed for sale.</p>
      <p className="gate-quiet"><Link href="/catalog">Category, instrument, and spare parts</Link> come from the catalog.</p>
      <form className="gate-form" onSubmit={save}>
        {error && <p className="gate-error">{error}</p>}
        <label htmlFor="category">Category</label>
        <select id="category" value={form.category_id} onChange={(event) => {
          set("category_id", event.target.value);
          set("catalog_model_id", "");
          set("catalog_part_id", "");
          setCatalogParts([]);
        }} required>
          <option value="">Choose</option>
          {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
        </select>
        <div className="gate-fields">
          <div>
            <InstrumentField
              categoryId={form.category_id}
              name={form.equipment_name}
              onName={(value) => {
                set("equipment_name", value);
                set("catalog_model_id", "");
                set("catalog_part_id", "");
                setCatalogParts([]);
              }}
              onChoose={(item) => {
                set("catalog_model_id", item.id);
                set("equipment_name", item.name);
                setCatalogParts(item.parts || []);
                const first = (item.parts || [])[0];
                set("catalog_part_id", first ? String(first.id) : "");
                set("part_name", first ? first.part_name : "");
              }}
              onOther={() => {
                set("catalog_model_id", "");
                setCatalogParts([]);
              }}
            />
          </div>
          <div>
            <label htmlFor="manufacturer">Manufacturer</label>
            <input id="manufacturer" value={form.original_brand} onChange={(event) => set("original_brand", event.target.value)} required />
          </div>
        </div>
        <div className="gate-fields">
          <div>
            <label htmlFor="model">Model</label>
            <input id="model" value={form.original_model} onChange={(event) => set("original_model", event.target.value)} required />
          </div>
          <div>
            <label htmlFor="revision">Revision</label>
            <input id="revision" value={form.instrument_revision} onChange={(event) => set("instrument_revision", event.target.value)} />
          </div>
        </div>
        <div className="gate-fields">
          <div>
            <label htmlFor="serial">Serial number</label>
            <input id="serial" value={form.serial_number} onChange={(event) => set("serial_number", event.target.value)} required />
          </div>
          <div>
            <label htmlFor="asset">Local asset number</label>
            <input id="asset" value={form.local_asset_number} onChange={(event) => set("local_asset_number", event.target.value)} />
          </div>
        </div>
        <div className="gate-fields">
          <div>
            <label htmlFor="state">Instrument state</label>
            <select id="state" value={form.operational_status} onChange={(event) => set("operational_status", event.target.value)}>
              <option value="operational">Operational</option>
              <option value="down">Down</option>
              <option value="condemned">Condemned</option>
            </select>
          </div>
          <div>
            <label htmlFor="condition">Working condition</label>
            <select id="condition" value={form.working_condition} onChange={(event) => set("working_condition", event.target.value)}>
              <option value="partially_working">Partially working</option>
              <option value="fully_working">Fully working</option>
              <option value="not_working">Not working</option>
            </select>
          </div>
        </div>
        <PartAssist
          categoryId={form.category_id}
          name={form.equipment_name}
          chosen={form.catalog_model_id}
          onFilled={(result) => {
            set("catalog_model_id", result.id || "");
            set("equipment_name", result.name || form.equipment_name);
            setCatalogParts(result.parts || []);
            const first = (result.parts || [])[0];
            set("catalog_part_id", first ? String(first.id) : "");
            set("part_name", first ? first.part_name : "");
          }}
        />
        <label htmlFor="part">Part you need</label>
        {catalogParts.length > 0 && (
          <select
            id="part"
            value={form.catalog_part_id || "other"}
            onChange={(event) => {
              const value = event.target.value;
              set("catalog_part_id", value);
              const chosen = catalogParts.find((part) => String(part.id) === value);
              if (chosen) set("part_name", chosen.part_name);
              else set("part_name", "");
            }}
          >
            {catalogParts.map((part) => <option key={part.id} value={part.id}>{part.part_name}</option>)}
            <option value="other">Other</option>
          </select>
        )}
        {(catalogParts.length === 0 || form.catalog_part_id === "other") && (
          <input id={catalogParts.length ? "part-other" : "part"} value={form.part_name} onChange={(event) => set("part_name", event.target.value)} required />
        )}
        <label htmlFor="note">Note</label>
        <textarea id="note" value={form.note} onChange={(event) => set("note", event.target.value)} required />
        <label className="gate-check">
          <input type="checkbox" checked={form.notify} onChange={(event) => set("notify", event.target.checked)} />
          Email me when a matching part is listed
        </label>
        <button className="gate-solid" type="submit">Save</button>
      </form>
    </>
  );
}
