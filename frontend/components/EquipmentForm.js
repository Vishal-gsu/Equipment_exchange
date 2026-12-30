"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import ChoicePills from "./ChoicePills";
import { DeclarationCheck } from "./DeclarationFields";
import FieldLabel from "./FieldLabel";
import { api } from "../lib/api";
import { SELL_DECLARATION } from "../lib/legalCopy";

const PHOTO_MAX = 4_000_000;
const PDF_MAX = 5_000_000;
const EMPTY_PART = { part_name: "", catalog_part_id: "", condition_code: "working", offered: false, offer_kind: "", price_inr: "", picked: false };

const EMPTY = {
  category_id: "",
  catalog_model_id: "",
  equipment_name: "",
  original_brand: "",
  original_model: "",
  instrument_revision: "",
  serial_number: "",
  local_asset_number: "",
  listing_reason: "down_parts",
  operational_status: "down",
  working_condition: "partially_working",
  parts: [{ ...EMPTY_PART, picked: true }],
};

function fold(value) {
  return String(value || "").trim().toLowerCase().replace(/\s+/g, " ");
}

function asPart(part) {
  return {
    part_name: part.part_name || "",
    catalog_part_id: part.catalog_part_id || part.id || "",
    condition_code: part.condition_code || "working",
    offered: Boolean(part.offer_kind),
    offer_kind: part.offer_kind || "",
    price_inr: part.price_inr || "",
    picked: part.picked !== false && Boolean((part.part_name || "").trim() || part.catalog_part_id),
  };
}

export default function EquipmentForm({ initial, equipmentId }) {
  const router = useRouter();
  const [categories, setCategories] = useState([]);
  const [catalogNames, setCatalogNames] = useState([]);
  const [form, setForm] = useState(() => {
    if (!initial) return EMPTY;
    return {
      ...EMPTY,
      ...initial,
      parts: (initial.parts || []).length ? initial.parts.map(asPart) : [{ ...EMPTY_PART, picked: true }],
    };
  });
  const [error, setError] = useState("");
  const [photo, setPhoto] = useState(null);
  const [pdf, setPdf] = useState(null);
  const [step, setStep] = useState(1);
  const [known, setKnown] = useState(false);
  const [looking, setLooking] = useState(false);
  const [declaration, setDeclaration] = useState(false);

  useEffect(() => {
    api("/api/categories").then(setCategories).catch((reason) => setError(reason.message));
  }, []);

  useEffect(() => {
    if (!form.category_id) {
      setCatalogNames([]);
      return;
    }
    api(`/api/catalog/names?category_id=${form.category_id}`)
      .then(setCatalogNames)
      .catch(() => setCatalogNames([]));
  }, [form.category_id]);

  function set(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function setPart(index, patch) {
    const parts = [...form.parts];
    parts[index] = { ...parts[index], ...patch };
    set("parts", parts);
  }

  function stepOneReady() {
    return form.category_id && form.equipment_name.trim() && form.original_brand.trim() && form.original_model.trim() && form.serial_number.trim();
  }

  function pickName(item) {
    setForm((current) => ({ ...current, equipment_name: item.name, catalog_model_id: item.id }));
  }

  function applyInstrument(item) {
    const saved = new Map(form.parts.filter((part) => part.part_name.trim()).map((part) => [fold(part.part_name), part]));
    const ticks = (item.parts || []).map((part) => {
      const previous = saved.get(fold(part.part_name));
      return {
        part_name: part.part_name,
        catalog_part_id: part.id,
        condition_code: previous?.condition_code || "working",
        offer_kind: previous?.offer_kind || "",
        offered: Boolean(previous?.offer_kind),
        price_inr: previous?.price_inr || "",
        picked: Boolean(previous),
      };
    });
    const extras = form.parts.filter((part) => part.part_name.trim() && !part.catalog_part_id && !ticks.some((tick) => fold(tick.part_name) === fold(part.part_name)));
    setForm((current) => ({
      ...current,
      catalog_model_id: item.id || "",
      parts: [...ticks, ...extras.map(asPart), ...(ticks.length || extras.length ? [] : [{ ...EMPTY_PART, picked: true }])],
    }));
  }

  async function goNext() {
    setError("");
    if (!stepOneReady()) {
      setError("Fill the category, equipment name, manufacturer, model, and serial number.");
      return;
    }
    setLooking(true);
    try {
      const prepared = await api("/api/catalog/prepare", {
        method: "POST",
        json: {
          category_id: Number(form.category_id),
          name: form.equipment_name.trim(),
          brand: form.original_brand.trim(),
          model: form.original_model.trim(),
        },
      });
      if (!prepared.allowed) {
        setError(prepared.reason || "This equipment is not listed on this portal.");
        return;
      }
      setKnown(Boolean(prepared.known));
      if (prepared.instrument?.parts?.length) applyInstrument(prepared.instrument);
      else if (!form.parts.some((part) => part.part_name.trim())) set("parts", [{ ...EMPTY_PART, picked: true }]);
      if (prepared.instrument?.id) set("catalog_model_id", prepared.instrument.id);
      setStep(2);
    } catch (reason) {
      setError(reason.message);
    } finally {
      setLooking(false);
    }
  }

  function takePhoto(file) {
    if (file && file.size > PHOTO_MAX) {
      setError("The photograph must be under 4 MB.");
      setPhoto(null);
      return;
    }
    setError("");
    setPhoto(file);
  }

  function takePdf(file) {
    if (file && file.size > PDF_MAX) {
      setError("The PDF must be under 5 MB.");
      setPdf(null);
      return;
    }
    setError("");
    setPdf(file);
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
    const picked = form.parts.filter((part) => part.picked && part.part_name.trim());
    if (!picked.length) {
      setError("Tick or name at least one part.");
      return;
    }
    if (!equipmentId && !declaration) {
      setError("Confirm the supply listing declaration before saving.");
      return;
    }
    const body = {
      ...form,
      category_id: Number(form.category_id),
      catalog_model_id: form.catalog_model_id ? Number(form.catalog_model_id) : null,
      parts: picked.map((part) => ({
        part_name: part.part_name,
        catalog_part_id: part.catalog_part_id ? Number(part.catalog_part_id) : null,
        condition_code: part.condition_code,
        offered: Boolean(part.offer_kind),
        offer_kind: part.offer_kind || "",
        price_inr: part.offer_kind === "sell" ? part.price_inr : null,
      })),
      declaration: equipmentId ? undefined : declaration,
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

  const typed = fold(form.equipment_name);
  const shownNames = catalogNames.filter((item) => !typed || fold(item.name).includes(typed) || typed.includes(fold(item.name)));
  const catalogParts = form.parts.filter((part) => part.catalog_part_id);
  const extraParts = form.parts.map((part, index) => ({ part, index })).filter(({ part }) => !part.catalog_part_id);
  const chosenParts = form.parts.map((part, index) => ({ part, index })).filter(({ part }) => part.picked && part.part_name.trim());

  return (
    <form className="gate-form" onSubmit={step === 1 ? (event) => { event.preventDefault(); goNext(); } : save}>
      {error && <p className="gate-error">{error}</p>}
      <p className="gate-quiet">Step {step} of 2 · {step === 1 ? "The instrument" : "The spare parts"}</p>
      {step === 1 && (
        <>
          <FieldLabel htmlFor="category" required>Category</FieldLabel>
          <select id="category" value={form.category_id} onChange={(event) => {
            setForm((current) => ({ ...current, category_id: event.target.value, catalog_model_id: "" }));
          }} required>
            <option value="">Choose</option>
            {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
          </select>
          <div className="gate-fields">
            <div>
              <FieldLabel htmlFor="equipment-name" required>Equipment name</FieldLabel>
              <input
                id="equipment-name"
                value={form.equipment_name}
                autoComplete="off"
                onChange={(event) => {
                  const value = event.target.value;
                  const hit = catalogNames.find((item) => fold(item.name) === fold(value));
                  setForm((current) => ({ ...current, equipment_name: value, catalog_model_id: hit ? hit.id : "" }));
                }}
                required
              />
            </div>
            <div>
              <FieldLabel htmlFor="manufacturer" required>Manufacturer</FieldLabel>
              <input id="manufacturer" value={form.original_brand} onChange={(event) => set("original_brand", event.target.value)} required />
            </div>
          </div>
          {form.category_id && shownNames.length > 0 && (
            <div className="gate-namelist">
              <p className="gate-quiet">Instruments already on this portal. Choose one if it is yours.</p>
              {shownNames.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`gate-line${String(form.catalog_model_id) === String(item.id) ? " is-on" : ""}`}
                  onClick={() => pickName(item)}
                >
                  {item.name}
                </button>
              ))}
            </div>
          )}
          <div className="gate-fields">
            <div>
              <FieldLabel htmlFor="model" required>Model</FieldLabel>
              <input id="model" value={form.original_model} onChange={(event) => set("original_model", event.target.value)} required />
            </div>
            <div>
              <FieldLabel htmlFor="revision">Revision</FieldLabel>
              <input id="revision" value={form.instrument_revision || ""} onChange={(event) => set("instrument_revision", event.target.value)} />
            </div>
          </div>
          <div className="gate-fields">
            <div>
              <FieldLabel htmlFor="serial" required>Serial number</FieldLabel>
              <input id="serial" value={form.serial_number} onChange={(event) => set("serial_number", event.target.value)} required />
            </div>
            <div>
              <FieldLabel htmlFor="asset">Local asset number</FieldLabel>
              <input id="asset" value={form.local_asset_number || ""} onChange={(event) => set("local_asset_number", event.target.value)} />
            </div>
          </div>
          <FieldLabel htmlFor="reason" required>Why are these parts available?</FieldLabel>
          <select id="reason" value={form.listing_reason || "down_parts"} onChange={(event) => set("listing_reason", event.target.value)}>
            <option value="retired">The instrument is retired</option>
            <option value="down_parts">The instrument is down, and these parts can still be used</option>
          </select>
          <button className="gate-solid" type="submit" disabled={looking}>{looking ? "Checking this instrument…" : "Next"}</button>
        </>
      )}
      {step === 2 && (
        <>
          <p className="gate-lead">{form.equipment_name}, {form.original_brand} {form.original_model}</p>
          {known && <p className="gate-quiet">These spare parts are already known for this instrument. Tick the ones you have.</p>}
          {!known && catalogParts.length > 0 && <p className="gate-quiet">This instrument can be listed. Tick the spare parts you have, or add another.</p>}
          {!known && catalogParts.length === 0 && <p className="gate-quiet">Name the spare parts you have.</p>}
          <FieldLabel required>Parts</FieldLabel>
          {catalogParts.length > 0 && (
            <div className="gate-ticks">
              {form.parts.map((part, index) => part.catalog_part_id ? (
                <label className={`gate-tick${part.picked ? " is-on" : ""}`} key={`${part.catalog_part_id}-${index}`}>
                  <input
                    type="checkbox"
                    checked={Boolean(part.picked)}
                    onChange={(event) => setPart(index, { picked: event.target.checked })}
                  />
                  {part.part_name}
                </label>
              ) : null)}
            </div>
          )}
          {chosenParts.filter(({ part }) => part.catalog_part_id).length > 0 && (
            <div className="gate-chosen">
              <p className="gate-quiet">Condition and offer for the parts you ticked</p>
              {chosenParts.filter(({ part }) => part.catalog_part_id).map(({ part, index }) => (
                <div className="gate-chosen-row" key={`chosen-${part.catalog_part_id}-${index}`}>
                  <strong>{part.part_name}</strong>
                  <ChoicePills
                    label={`${part.part_name} condition`}
                    value={part.condition_code}
                    options={[["working", "Working"], ["faulty", "Faulty"], ["missing", "Missing"]]}
                    onChange={(condition_code) => setPart(index, { condition_code, offer_kind: condition_code === "working" ? part.offer_kind : "" })}
                  />
                  {part.condition_code === "working" ? (
                    <ChoicePills
                      label={`${part.part_name} offer`}
                      value={part.offer_kind || "keep"}
                      options={[["keep", "Keep"], ["sell", "Sell"], ["donate", "Donate"]]}
                      onChange={(choice) => setPart(index, { offer_kind: choice === "keep" ? "" : choice, offered: choice !== "keep" })}
                    />
                  ) : (
                    <p className="gate-quiet">A faulty or missing part stays on the record and cannot be sold or donated.</p>
                  )}
                  {part.offer_kind === "sell" && (
                    <input
                      aria-label={`${part.part_name} price in rupees`}
                      inputMode="decimal"
                      placeholder="Price ₹"
                      value={part.price_inr || ""}
                      onChange={(event) => setPart(index, { price_inr: event.target.value })}
                      required
                    />
                  )}
                </div>
              ))}
            </div>
          )}
          {extraParts.map(({ part, index }) => (
            <div className="gate-chosen-row" key={`extra-${index}`}>
              <input
                aria-label="Part name"
                placeholder="Part name"
                value={part.part_name}
                onChange={(event) => setPart(index, { part_name: event.target.value, picked: true })}
                required={catalogParts.length === 0 && index === extraParts[0]?.index}
              />
              <ChoicePills
                label="Part condition"
                value={part.condition_code}
                options={[["working", "Working"], ["faulty", "Faulty"], ["missing", "Missing"]]}
                onChange={(condition_code) => setPart(index, { condition_code, offer_kind: condition_code === "working" ? part.offer_kind : "" })}
              />
              {part.condition_code === "working" ? (
                <ChoicePills
                  label="Keep, sell, or donate"
                  value={part.offer_kind || "keep"}
                  options={[["keep", "Keep"], ["sell", "Sell"], ["donate", "Donate"]]}
                  onChange={(choice) => setPart(index, { offer_kind: choice === "keep" ? "" : choice, offered: choice !== "keep" })}
                />
              ) : (
                <p className="gate-quiet">A faulty or missing part stays on the record and cannot be sold or donated.</p>
              )}
              {part.offer_kind === "sell" && (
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
              onClick={() => set("parts", [...form.parts, { ...EMPTY_PART, picked: true }])}
            >
              Add a part
            </button>
          </p>
          <FieldLabel htmlFor="photo">Photograph</FieldLabel>
          <input id="photo" type="file" accept="image/jpeg,image/png,image/gif,image/webp,image/*" onChange={(event) => takePhoto(event.target.files?.[0] || null)} />
          <p className="gate-quiet">The instrument, and the part if it is already removed. Other institutes see this picture. Up to 4 MB.</p>
          <FieldLabel htmlFor="pdf">Bill, invoice, or asset record</FieldLabel>
          <input id="pdf" type="file" accept="application/pdf,.pdf" onChange={(event) => takePdf(event.target.files?.[0] || null)} />
          <p className="gate-quiet">This PDF identifies the instrument, including the serial number and other identifying details. It stays at your institute. Up to 5 MB.</p>
          {!equipmentId && (
            <DeclarationCheck id="sell-declaration" checked={declaration} onChange={setDeclaration}>
              {SELL_DECLARATION}
            </DeclarationCheck>
          )}
          <div className="gate-row-actions">
            <button className="gate-line" type="button" onClick={() => setStep(1)}>Back</button>
            <button className="gate-solid" type="submit">Save</button>
          </div>
        </>
      )}
    </form>
  );
}
