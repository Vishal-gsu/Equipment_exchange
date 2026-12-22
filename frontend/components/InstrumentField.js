"use client";

import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function InstrumentField({ categoryId, name, onName, onChoose, onOther }) {
  const [matches, setMatches] = useState([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!categoryId) {
      setMatches([]);
      return undefined;
    }
    let current = true;
    const handle = window.setTimeout(() => {
      const query = new URLSearchParams({ category_id: String(categoryId), q: name || "" });
      api(`/api/catalog?${query.toString()}`)
        .then((rows) => {
          if (current) setMatches(rows);
        })
        .catch(() => {
          if (current) setMatches([]);
        });
    }, 200);
    return () => {
      current = false;
      window.clearTimeout(handle);
    };
  }, [categoryId, name]);

  return (
    <div>
      <label htmlFor="equipment-name">Equipment name</label>
      <input
        id="equipment-name"
        value={name}
        autoComplete="off"
        onChange={(event) => {
          onName(event.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        required
      />
      {open && categoryId && (
        <div className="gate-suggest">
          {matches.map((item) => (
            <button
              key={item.id}
              type="button"
              className="gate-line"
              onClick={() => {
                onChoose(item);
                setOpen(false);
              }}
            >
              {item.name}
            </button>
          ))}
          <button
            type="button"
            className="gate-line"
            onClick={() => {
              onOther();
              setOpen(false);
            }}
          >
            Other
          </button>
        </div>
      )}
    </div>
  );
}
