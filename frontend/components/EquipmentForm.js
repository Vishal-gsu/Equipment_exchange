"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import InstrumentField from "./InstrumentField";
import PartAssist from "./PartAssist";
import { api } from "../lib/api";

const EMPTY = {
  category_id: "",
  catalog_model_id: "",
  equipment_name: "",
  original_brand: "",
  original_model: "",
  instrument_revision: "",
  serial_number: "",
  local_asset_number: "",
  operational_status: "down",
  working_condition: "not_working",
  parts: [{ part_name: "", catalog_part_id: "", condition_code: "faulty", offered: false, price_inr: "" }],
};

export default function EquipmentForm({ initial, equipmentId }) {
  const router = useRouter();
  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState(initial || EMPTY);
  const [error, setError] = useState("");
  const [photo, setPhoto] = useState(null);
  const [pdf, setPdf] = useState(null);
  const [hint, setHint] = useState("");

  useEffect(() => {
    api("/api/categories").then(setCategories).catch((reason) => setError(reason.message));
  }, []);

  function set(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function setPart(index, patch) {
    const parts = [...form.parts];
    parts[index] = { ...parts[index], ...patch };
    set("parts", parts);
  }

  async function upload(id, kind, file) {
    const data = new FormData();
    data.append("kind", kind);
    data.append("upload", file);
    await api(`/api/equipment/${id}/files`, { method: "POST", body: data });
  }

  async function save(event) {
    event.preventDefault();
    setError("");
    const body = {
      ...form,
      category_id: Number(form.category_id),
      catalog_model_id: form.catalog_model_id ? Number(form.catalog_model_id) : null,
      parts: form.parts
        .filter((part) => part.part_name.trim())
        .map((part) => ({
          part_name: part.part_name,
          catalog_part_id: part.catalog_part_id ? Number(part.catalog_part_id) : null,
          condition_code: part.condition_code,
          offered: Boolean(part.offered),
          price_inr: part.offered ? part.price_inr : null,
        })),
    };
    try {
      const saved = equipmentId
        ? await api(`/api/equipment/${equipmentId}`, { method: "PATCH", json: body })
        : await api("/api/equipment", { method: "POST", json: body });
      const id = equipmentId || saved.id;
      if (photo) await upload(id, "image", photo);
      if (pdf) await upload(id, "pdf", pdf);
      if (equipmentId) {
        router.push("/profile");
        router.refresh();
      } else {
        router.push(`/sell/result/${id}`);
      }
    } catch (reason) {
      setError(reason.message);
    }
  }

  return (
    <form className="gate-form" onSubmit={save}>
      {error && <p className="gate-error">{error}</p>}
      <label htmlFor="category">Category</label>
      <select id="category" value={form.category_id} onChange={(event) => {
        set("category_id", event.target.value);
        set("catalog_model_id", "");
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
            }}
            onChoose={(item) => {
              setHint("");
              setForm((current) => ({
                ...current,
                catalog_model_id: item.id,
                equipment_name: item.name,
                parts: (item.parts || []).map((part) => ({
                  part_name: part.part_name,
                  catalog_part_id: part.id,
                  condition_code: "faulty",
                  offered: false,
                  price_inr: "",
                })),
              }));
            }}
            onOther={() => set("catalog_model_id", "")}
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
          <input id="revision" value={form.instrument_revision || ""} onChange={(event) => set("instrument_revision", event.target.value)} />
        </div>
      </div>
      <div className="gate-fields">
        <div>
          <label htmlFor="serial">Serial number</label>
          <input id="serial" value={form.serial_number} onChange={(event) => set("serial_number", event.target.value)} required />
        </div>
        <div>
          <label htmlFor="asset">Local asset number</label>
          <input id="asset" value={form.local_asset_number || ""} onChange={(event) => set("local_asset_number", event.target.value)} />
        </div>
      </div>
      <div className="gate-fields">
        <div>
          <label htmlFor="state">Instrument state</label>
          <select id="state" value={form.operational_status} onChange={(event) => set("operational_status", event.target.value)}>
            <option value="down">Down</option>
            <option value="operational">Operational</option>
            <option value="condemned">Condemned</option>
          </select>
        </div>
        <div>
          <label htmlFor="condition">Working condition</label>
          <select id="condition" value={form.working_condition} onChange={(event) => set("working_condition", event.target.value)}>
            <option value="fully_working">Fully working</option>
            <option value="partially_working">Partially working</option>
            <option value="not_working">Not working</option>
          </select>
        </div>
      </div>
      <PartAssist
        categoryId={form.category_id}
        name={form.equipment_name}
        chosen={form.catalog_model_id}
        onFilled={(result) => {
          setForm((current) => ({
            ...current,
            catalog_model_id: result.id || "",
            equipment_name: result.name || current.equipment_name,
            parts: (result.parts || []).map((part) => ({
              part_name: part.part_name,
              catalog_part_id: part.id,
              condition_code: "faulty",
              offered: false,
              price_inr: "",
            })),
          }));
        }}
      />
      {hint && <p className="gate-quiet">{hint}</p>}
      <label>Parts</label>
      {form.parts.map((part, index) => (
        <div className="gate-part" key={index}>
          <input
            aria-label="Part name"
            placeholder="Part name"
            value={part.part_name}
            onChange={(event) => setPart(index, { part_name: event.target.value })}
          />
          <select aria-label="Part condition" value={part.condition_code} onChange={(event) => setPart(index, { condition_code: event.target.value })}>
            <option value="working">Working</option>
            <option value="faulty">Faulty</option>
            <option value="missing">Missing</option>
          </select>
          <label className="gate-check">
            <input
              type="checkbox"
              checked={Boolean(part.offered)}
              onChange={(event) => setPart(index, { offered: event.target.checked })}
            />
            Offer this part
          </label>
          {part.offered && (
            <input
              aria-label="Price in rupees"
              inputMode="decimal"
              placeholder="Price ₹"
              value={part.price_inr || ""}
              onChange={(event) => setPart(index, { price_inr: event.target.value })}
              required
            />
          )}
        </div>
      ))}
      <p>
        <button
          type="button"
          className="gate-line"
          onClick={() => set("parts", [...form.parts, { part_name: "", catalog_part_id: "", condition_code: "working", offered: true, price_inr: "" }])}
        >
          Add a part
        </button>
      </p>
      <label htmlFor="photo">Photograph</label>
      <input id="photo" type="file" accept="image/*" onChange={(event) => setPhoto(event.target.files?.[0] || null)} />
      <label htmlFor="pdf">PDF</label>
      <input id="pdf" type="file" accept="application/pdf,.pdf" onChange={(event) => setPdf(event.target.files?.[0] || null)} />
      <p className="gate-quiet">The PDF stays at your institute. Other institutes do not see it.</p>
      <button className="gate-solid" type="submit">Save</button>
    </form>
  );
}
