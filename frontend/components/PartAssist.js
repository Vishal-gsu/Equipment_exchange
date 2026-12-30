"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";

export default function PartAssist({ categoryId, name, chosen, onFilled }) {
  const [finding, setFinding] = useState(false);
  const [hint, setHint] = useState("");
  const filled = useRef(onFilled);
  const seen = useRef("");
  filled.current = onFilled;

  useEffect(() => {
    const typed = (name || "").trim();
    if (!categoryId || chosen || typed.length < 3 || seen.current === `${categoryId}:${typed}`) {
      return undefined;
    }
    let current = true;
    const handle = window.setTimeout(async () => {
      seen.current = `${categoryId}:${typed}`;
      setFinding(true);
      setHint("");
      try {
        const query = new URLSearchParams({ category_id: String(categoryId), name: typed });
        const result = await api(`/api/catalog/lookup?${query.toString()}`);
        if (!current) return;
        const exact = result.exact;
        if (exact && exact.parts && exact.parts.length) {
          filled.current(exact);
          setHint("Usual parts filled from the catalog.");
        } else {
          setHint("Unknown names are checked when you continue, not while typing.");
        }
      } catch (reason) {
        if (current) setHint(reason.message);
      } finally {
        if (current) setFinding(false);
      }
    }, 700);
    return () => {
      current = false;
      window.clearTimeout(handle);
    };
  }, [categoryId, name, chosen]);

  if (!categoryId || chosen) return null;
  return <p className="gate-quiet">{finding ? "Looking up usual parts…" : hint}</p>;
}
