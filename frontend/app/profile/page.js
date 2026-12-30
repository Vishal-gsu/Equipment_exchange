"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CategoryArtwork, IconEmpty, IconHub } from "../../components/BrandSvg";
import { api, fileUrl } from "../../lib/api";

function orderCount(rows) {
  const waiting = rows.filter((row) => row.status === "institute" || row.status === "requested").length;
  const accepted = rows.filter((row) => ["approved", "chosen", "handed_over"].includes(row.status)).length;
  const refused = rows.filter((row) => row.status === "refused" || row.status === "home_refused" || row.status === "closed").length;
  if (!rows.length) return "None yet";
  return `${waiting} waiting · ${accepted} accepted · ${refused} refused`;
}

const BANDS = [
  ["private", "Recorded here", "Private"],
  ["draft", "Not in the directory", "Saved"],
  ["approved", "In the directory", "In directory"],
  ["rejected", "Removed from the directory", "Removed"],
];

function groupRequests(rows, key) {
  const groups = [];
  const seen = new Map();
  rows.forEach((row) => {
    const name = row[key] || "Instrument";
    if (!seen.has(name)) {
      const group = { name, rows: [] };
      seen.set(name, group);
      groups.push(group);
    }
    seen.get(name).rows.push(row);
  });
  return groups;
}

export default function ProfilePage() {
  const [actor, setActor] = useState(undefined);
  const [bands, setBands] = useState(null);
  const [orders, setOrders] = useState([]);
  const [incoming, setIncoming] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [open, setOpen] = useState("");

  function load() {
    api("/api/equipment").then(setBands).catch((reason) => setError(reason.message));
    api("/api/requests").then(setOrders).catch((reason) => setError(reason.message));
    api("/api/approvals").then(setIncoming).catch(() => setIncoming([]));
  }

  useEffect(() => {
    api("/api/me").then((data) => {
      setActor(data.actor);
      if (data.actor?.roles?.length) load();
    }).catch(() => setActor(null));
  }, []);

  async function act(id, action) {
    setError("");
    setNotice("");
    try {
      const saved = await api(`/api/equipment/${id}/${action}`, { method: "POST" });
      if (action === "withdraw") setNotice("It was removed from the directory.");
      else if (saved?.publication_status === "draft") setNotice("It is waiting to be listed.");
      else setNotice("It is in the directory.");
      load();
    } catch (reason) {
      setError(reason.message);
    }
  }

  function toggle(key) {
    setOpen((current) => (current === key ? "" : key));
  }

  if (actor === undefined || (actor?.roles?.length && !bands && !error)) return <p className="gate-quiet">Loading…</p>;
  if (!actor) return <p className="gate-quiet">Sign in to open your profile.</p>;
  if (!actor.roles.length) {
    return (
      <>
        <h1>Profile</h1>
        <p className="gate-lead">You are at {actor.institution_name}. You do not have a duty yet, so this page is all that opens.</p>
      </>
    );
  }

  const sentGroups = groupRequests(orders, "own_equipment_name");
  const receivedGroups = groupRequests(incoming, "equipment_name");

  return (
    <>
      <h1>Profile</h1>
      <p className="gate-lead">{actor.display_name} · {actor.institution_name}{actor.city ? ` · ${actor.city}` : ""}</p>
      <nav className="gate-hub" aria-label="Your work">
        <a className={`gate-hub-card${open === "institute" ? " is-open" : ""}`} href="#institute" onClick={(event) => { event.preventDefault(); toggle("institute"); }}>
          <span className="gate-hub-icon"><IconHub kind="people" /></span>
          <div><strong>Institute</strong><span>{actor.institution_name}</span></div>
        </a>
        <a className={`gate-hub-card${open === "equipment" ? " is-open" : ""}`} href="#equipment" onClick={(event) => { event.preventDefault(); toggle("equipment"); }}>
          <span className="gate-hub-icon"><IconHub kind="equipment" /></span>
          <div><strong>Equipment</strong><span>Instruments uploaded for sale</span></div>
        </a>
        <a className={`gate-hub-card${open === "sent" ? " is-open" : ""}`} href="#sent" onClick={(event) => { event.preventDefault(); toggle("sent"); }}>
          <span className="gate-hub-icon"><IconHub kind="requests" /></span>
          <div><strong>Requests sent</strong><span>{orderCount(orders)}</span></div>
        </a>
        {actor.can_review && (
          <a className={`gate-hub-card${open === "received" ? " is-open" : ""}`} href="#received" onClick={(event) => { event.preventDefault(); toggle("received"); }}>
            <span className="gate-hub-icon"><IconHub kind="approvals" /></span>
            <div><strong>Requests received</strong><span>{orderCount(incoming)}</span></div>
          </a>
        )}
        {actor.can_people && (
          <Link className="gate-hub-card" href="/people">
            <span className="gate-hub-icon"><IconHub kind="people" /></span>
            <div><strong>People</strong><span>Who can use this institute</span></div>
          </Link>
        )}
        {actor.can_review && (
          <Link className="gate-hub-card" href="/admin">
            <span className="gate-hub-icon"><IconHub kind="figures" /></span>
            <div><strong>Figures</strong><span>Listings, asks, and request counts</span></div>
          </Link>
        )}
        {actor.can_operate && (
          <Link className="gate-hub-card" href="/operator">
            <span className="gate-hub-icon"><IconHub kind="figures" /></span>
            <div><strong>Portal listings</strong><span>Every institute</span></div>
          </Link>
        )}
      </nav>
      {notice && <p className="gate-notice">{notice}</p>}
      {error && <p className="gate-error">{error}</p>}

      <section className="gate-section" id="institute">
        <button className="gate-fold" type="button" aria-expanded={open === "institute"} onClick={() => toggle("institute")}>
          Institute
          <span>{open === "institute" ? "Hide" : "Show"}</span>
        </button>
        {open === "institute" && (
          <p>{actor.institution_name}{actor.position ? ` · ${actor.position}` : ""}{actor.city ? ` · ${actor.city}` : ""}</p>
        )}
      </section>

      <section className="gate-section" id="equipment">
        <button className="gate-fold" type="button" aria-expanded={open === "equipment"} onClick={() => toggle("equipment")}>
          Equipment
          <span>{open === "equipment" ? "Hide" : "Show"}</span>
        </button>
        {open === "equipment" && BANDS.every(([key]) => bands[key].length === 0) && (
          <div className="gate-empty">
            <IconEmpty size={32} />
            <p className="gate-quiet">Nothing is recorded yet.</p>
          </div>
        )}
        {open === "equipment" && BANDS.map(([key, title, badge]) => bands[key].length > 0 && (
          <div key={key}>
            <h3 className="gate-band-head">{title}</h3>
            <div className="gate-cards">
              {bands[key].map((item) => (
                <article key={item.id} className="gate-card">
                  {item.image_id ? (
                    <img className="gate-shot" src={fileUrl(item.image_id)} alt={item.equipment_name} />
                  ) : (
                    <CategoryArtwork category={item.category_name} compact />
                  )}
                  <div className="gate-badge-row" style={{ marginTop: 0, marginBottom: "0.35rem" }}>
                    <span className="gate-badge">{item.review_status === "refused" ? "Not listed" : item.review_status === "held" ? "Held" : item.review_status === "pending" ? "Waiting for review" : badge}</span>
                  </div>
                  <h3>{item.equipment_name}</h3>
                  <p>{item.original_brand} {item.original_model}</p>
                  <p>Serial {item.serial_number}</p>
                  {item.review_note && <p className="gate-quiet">{item.review_note}</p>}
                  <p>{item.parts.map((part) => `${part.part_name} (${part.condition_code}${part.offer_kind ? `, ${part.offer_kind}` : ""}${part.offer_kind === "sell" && part.price_inr ? `, ₹${Number(part.price_inr).toLocaleString("en-IN")}` : ""})`).join(", ")}</p>
                  <div className="gate-row-actions">
                    <Link className="gate-line" href={`/equipment/${item.id}`}>Edit</Link>
                    {item.can_offer && <button className="gate-solid" type="button" onClick={() => act(item.id, "offer")}>Add to the directory</button>}
                    {item.can_publish && <button className="gate-solid" type="button" onClick={() => act(item.id, "publish")}>List in directory</button>}
                    {item.can_withdraw && <button className="gate-line gate-line-danger" type="button" onClick={() => act(item.id, "withdraw")}>Remove</button>}
                    {item.can_restore && <button className="gate-solid" type="button" onClick={() => act(item.id, "restore")}>List again</button>}
                  </div>
                </article>
              ))}
            </div>
          </div>
        ))}
      </section>

      <section className="gate-section" id="sent">
        <button className="gate-fold" type="button" aria-expanded={open === "sent"} onClick={() => toggle("sent")}>
          Requests sent
          <span>{open === "sent" ? "Hide" : orderCount(orders)}</span>
        </button>
        {open === "sent" && orders.length === 0 && <p className="gate-quiet">No requests yet.</p>}
        {open === "sent" && sentGroups.map((group) => (
          <div key={group.name}>
            <h3 className="gate-band-head">{group.name}</h3>
            <div className="gate-cards">
              {group.rows.map((row) => (
                <Link key={row.id} className="gate-card" href={`/requests/${row.id}`}>
                  <p className="gate-kicker">{row.code} · {row.label}</p>
                  <h3>{row.spare_part_name}</h3>
                  <p>Asked of {row.owner_name}</p>
                </Link>
              ))}
            </div>
          </div>
        ))}
      </section>

      {actor.can_review && (
        <section className="gate-section" id="received">
          <button className="gate-fold" type="button" aria-expanded={open === "received"} onClick={() => toggle("received")}>
            Requests received
            <span>{open === "received" ? "Hide" : orderCount(incoming)}</span>
          </button>
          {open === "received" && incoming.length === 0 && <p className="gate-quiet">No requests yet.</p>}
          {open === "received" && receivedGroups.map((group) => (
            <div key={group.name}>
              <h3 className="gate-band-head">{group.name}</h3>
              <div className="gate-cards">
                {group.rows.map((row) => (
                  <Link key={row.id} className="gate-card" href="/approvals">
                    <p className="gate-kicker">{row.code} · {row.label}</p>
                    <h3>{row.spare_part_name}</h3>
                    <p>Asked by {row.requester_institution}</p>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </section>
      )}
    </>
  );
}
