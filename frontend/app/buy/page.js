"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { DeclarationCheck } from "../../components/DeclarationFields";
import FieldLabel from "../../components/FieldLabel";
import { api } from "../../lib/api";
import { BUY_DECLARATION } from "../../lib/legalCopy";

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
  listing_reason: "down",
  operational_status: "down",
  working_condition: "not_working",
  part_name: "",
  note: "",
  notify: true,
};

function fold(value) {
  return String(value || "").trim().toLowerCase().replace(/\s+/g, " ");
}

export default function BuyPage() {
  const router = useRouter();
  const [categories, setCategories] = useState([]);
  const [catalogNames, setCatalogNames] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [parts, setParts] = useState([{ catalog_part_id: "", part_name: "", picked: true }]);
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

  function stepOneReady() {
    return form.category_id && form.equipment_name.trim() && form.original_brand.trim() && form.original_model.trim() && form.serial_number.trim();
  }

  function pickName(item) {
    setForm((current) => ({ ...current, equipment_name: item.name, catalog_model_id: item.id }));
  }

  function applyInstrument(item) {
    const saved = new Set(parts.filter((part) => part.picked && part.part_name.trim()).map((part) => fold(part.part_name)));
    const ticks = (item.parts || []).map((part) => ({
      catalog_part_id: part.id,
      part_name: part.part_name,
      picked: saved.has(fold(part.part_name)),
    }));
    setForm((current) => ({
      ...current,
      catalog_model_id: item.id || "",
    }));
    setParts(ticks.length ? ticks : [{ catalog_part_id: "", part_name: "", picked: true }]);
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
      else setParts([{ catalog_part_id: "", part_name: "", picked: true }]);
      if (prepared.instrument?.id) set("catalog_model_id", prepared.instrument.id);
      setStep(2);
    } catch (reason) {
      setError(reason.message);
    } finally {
      setLooking(false);
    }
  }

  async function save(event) {
    event.preventDefault();
    setError("");
    const picked = parts.filter((part) => part.picked && part.part_name.trim());
    if (!picked.length) {
      setError("Tick or name at least one part.");
      return;
    }
    if (!declaration) {
      setError("Confirm the demand listing declaration before saving.");
      return;
    }
    try {
      await api("/api/needs", {
        method: "POST",
        json: {
          ...form,
          category_id: Number(form.category_id),
          catalog_model_id: form.catalog_model_id ? Number(form.catalog_model_id) : null,
          catalog_part_id: picked[0]?.catalog_part_id ? Number(picked[0].catalog_part_id) : null,
          part_name: picked[0]?.part_name || form.part_name,
          parts: picked.map((part) => ({
            part_name: part.part_name,
            catalog_part_id: part.catalog_part_id ? Number(part.catalog_part_id) : null,
          })),
          declaration: true,
        },
      });
      router.push("/match");
    } catch (reason) {
      setError(reason.message);
    }
  }

  const typed = fold(form.equipment_name);
  const shownNames = catalogNames.filter((item) => !typed || fold(item.name).includes(typed) || typed.includes(fold(item.name)));
  const catalogParts = parts.filter((part) => part.catalog_part_id);
  const extraParts = parts.map((part, index) => ({ part, index })).filter(({ part }) => !part.catalog_part_id);

  return (
    <>
      <h1>Buy spares</h1>
      <p className="gate-lead">Record the instrument you have, then tick the parts it needs. Saving keeps them with your request. It is not listed for sale.</p>
      <p className="gate-quiet">Next checks the instrument the same way Sell does. The check uses the category, name, manufacturer, and model. Serial numbers stay private.</p>
      <form className="gate-form" onSubmit={step === 1 ? (event) => { event.preventDefault(); goNext(); } : save}>
        {error && <p className="gate-error">{error}</p>}
        <p className="gate-quiet">Step {step} of 2 · {step === 1 ? "The instrument" : "The parts you need"}</p>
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
                <input id="revision" value={form.instrument_revision} onChange={(event) => set("instrument_revision", event.target.value)} />
              </div>
            </div>
            <div className="gate-fields">
              <div>
                <FieldLabel htmlFor="serial" required>Serial number</FieldLabel>
                <input id="serial" value={form.serial_number} onChange={(event) => set("serial_number", event.target.value)} required />
              </div>
              <div>
                <FieldLabel htmlFor="asset">Local asset number</FieldLabel>
                <input id="asset" value={form.local_asset_number} onChange={(event) => set("local_asset_number", event.target.value)} />
              </div>
            </div>
            <FieldLabel htmlFor="reason" required>Why does this instrument need a part?</FieldLabel>
            <select id="reason" value={form.listing_reason} onChange={(event) => set("listing_reason", event.target.value)}>
              <option value="down">It is down</option>
              <option value="runs_failed">It still runs, but this part has failed</option>
            </select>
            <button className="gate-solid" type="submit" disabled={looking}>{looking ? "Checking this instrument…" : "Next"}</button>
          </>
        )}
        {step === 2 && (
          <>
            <p className="gate-lead">{form.equipment_name}, {form.original_brand} {form.original_model}</p>
            {known && <p className="gate-quiet">Tick the spare parts this instrument needs.</p>}
            {!known && catalogParts.length > 0 && <p className="gate-quiet">This instrument can be listed. Tick the spare parts you need, or add another.</p>}
            {!known && catalogParts.length === 0 && <p className="gate-quiet">Name the spare parts you need.</p>}
            <FieldLabel required>Parts you need</FieldLabel>
            {catalogParts.length > 0 && (
              <div className="gate-ticks">
                {parts.map((row, index) => row.catalog_part_id ? (
                  <label className={`gate-tick${row.picked ? " is-on" : ""}`} key={`${row.catalog_part_id}-${index}`}>
                    <input
                      type="checkbox"
                      checked={Boolean(row.picked)}
                      onChange={(event) => {
                        const next = [...parts];
                        next[index] = { ...next[index], picked: event.target.checked };
                        setParts(next);
                      }}
                    />
                    {row.part_name}
                  </label>
                ) : null)}
              </div>
            )}
            {extraParts.map(({ part, index }) => (
              <div className="gate-part" key={`extra-${index}`}>
                <input
                  aria-label="Part name"
                  placeholder="Part name"
                  value={part.part_name}
                  onChange={(event) => {
                    const next = [...parts];
                    next[index] = { ...next[index], part_name: event.target.value, picked: true };
                    setParts(next);
                  }}
                  required={catalogParts.length === 0 && index === extraParts[0]?.index}
                />
              </div>
            ))}
            <p>
              <button type="button" className="gate-line" onClick={() => setParts([...parts, { catalog_part_id: "", part_name: "", picked: true }])}>
                Add another part
              </button>
            </p>
            <FieldLabel htmlFor="note" required>Note</FieldLabel>
            <textarea id="note" value={form.note} onChange={(event) => set("note", event.target.value)} required />
            <label className="gate-check">
              <input type="checkbox" checked={form.notify} onChange={(event) => set("notify", event.target.checked)} />
              Email me when a matching part is listed
            </label>
            <DeclarationCheck id="buy-declaration" checked={declaration} onChange={setDeclaration}>
              {BUY_DECLARATION}
            </DeclarationCheck>
            <div className="gate-row-actions">
              <button className="gate-line" type="button" onClick={() => setStep(1)}>Back</button>
              <button className="gate-solid" type="submit">Save</button>
            </div>
          </>
        )}
      </form>
    </>
  );
}
