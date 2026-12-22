"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";

export default function PartAssist({ categoryId, name, chosen, onFilled }) {
  const [ready, setReady] = useState(false);
  const [finding, setFinding] = useState(false);
  const [hint, setHint] = useState("");
  const filled = useRef(onFilled);
  const seen = useRef("");
  filled.current = onFilled;

  useEffect(() => {
    api("/api/llm/status")
      .then((data) => setReady(Boolean(data.configured)))
      .catch(() => setReady(false));
  }, []);

  useEffect(() => {
    const typed = (name || "").trim();
    if (!ready || !categoryId || chosen || typed.length < 3 || seen.current === `${categoryId}:${typed}`) {
      return undefined;
    }
    let current = true;
    const handle = window.setTimeout(async () => {
      seen.current = `${categoryId}:${typed}`;
      setFinding(true);
      setHint("");
      try {
        const result = await api("/api/catalog/suggest", {
          method: "POST",
          json: { category_id: Number(categoryId), name: typed },
        });
        if (!current) return;
        if (result.parts && result.parts.length) {
          filled.current(result);
          setHint(result.called ? "Usual parts filled from the model." : "Usual parts filled from the catalog.");
        } else {
          setHint("No usual parts yet. Type the spare yourself.");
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
  }, [ready, categoryId, name, chosen]);

  if (!categoryId || chosen) return null;
  if (!ready) return <p className="gate-quiet">Add LLM_API_KEY in the env to fill usual spare parts.</p>;
  return <p className="gate-quiet">{finding ? "Looking up usual parts…" : hint}</p>;
}
