"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, clearDevActor, notifyActor } from "../lib/api";

const ROLE = {
  IN: "Institute admin",
  NODAL: "Nodal officer",
  CUSTODIAN: "Custodian",
};

export default function DevBench() {
  const router = useRouter();
  const [institutes, setInstitutes] = useState(null);
  const [open, setOpen] = useState(false);
  const [picked, setPicked] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/api/dev/bench")
      .then((data) => setInstitutes(data.institutes || []))
      .catch(() => setInstitutes([]));
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    function onKey(event) {
      if (event.key === "Escape") {
        setOpen(false);
        setPicked(null);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  if (!institutes || institutes.length === 0) return null;

  async function enter(person) {
    setBusy(true);
    setError("");
    try {
      clearDevActor();
      await api("/api/dev/login", { method: "POST", json: { user_id: person.user_id } });
      notifyActor();
      router.push("/home");
    } catch (reason) {
      setError(reason.message);
      setBusy(false);
    }
  }

  return (
    <aside className={open ? "gate-dev open" : "gate-dev"} aria-label="Development sign-in">
      <button
        className="gate-dev-tab"
        type="button"
        aria-expanded={open}
        onClick={() => {
          setOpen((current) => !current);
          setPicked(null);
          setError("");
        }}
      >
        Dev
      </button>
      {open && (
        <div className="gate-dev-list">
          {picked ? (
            <>
              <p className="gate-dev-heading">{picked.name}</p>
              <button className="gate-dev-choice" type="button" onClick={() => setPicked(null)}>
                All institutes
              </button>
              {picked.people.map((person) => (
                <button
                  key={person.user_id}
                  className="gate-dev-choice"
                  type="button"
                  disabled={busy}
                  onClick={() => enter(person)}
                >
                  {person.display_name}
                  <span>{ROLE[person.role] || person.role}</span>
                </button>
              ))}
            </>
          ) : (
            institutes.map((institute) => (
              <button
                key={institute.name}
                className="gate-dev-choice"
                type="button"
                onClick={() => setPicked(institute)}
              >
                {institute.name}
              </button>
            ))
          )}
          {error && <p className="gate-error">{error}</p>}
        </div>
      )}
    </aside>
  );
}
