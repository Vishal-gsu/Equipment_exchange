"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CategoryArtwork, IconEmpty, IconHub } from "../../components/BrandSvg";
import { api, fileUrl } from "../../lib/api";

function orderCount(rows) {
  const waiting = rows.filter((row) => row.status === "institute" || row.status === "requested").length;
  const accepted = rows.filter((row) => row.status === "approved").length;
  const refused = rows.filter((row) => row.status === "refused" || row.status === "home_refused").length;
  if (!rows.length) return "None yet";
  return `${waiting} waiting · ${accepted} accepted · ${refused} refused`;
}

const BANDS = [
  ["private", "Recorded here", "Private"],
  ["draft", "Waiting to be listed", "Draft"],
  ["approved", "In the directory", "In directory"],
  ["rejected", "Removed from the directory", "Removed"],
];

export default function ProfilePage() {
  const [actor, setActor] = useState(undefined);
  const [bands, setBands] = useState(null);
  const [orders, setOrders] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [open, setOpen] = useState("");

  function load() {
    api("/api/equipment").then(setBands).catch((reason) => setError(reason.message));
    api("/api/requests").then(setOrders).catch((reason) => setError(reason.message));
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

  return (
    <>
      <h1>Profile</h1>
      <p className="gate-lead">{actor.display_name} · {actor.institution_name}</p>
      <nav className="gate-hub" aria-label="Your work">
        <a className={`gate-hub-card${open === "equipment" ? " is-open" : ""}`} href="#equipment" onClick={(event) => { event.preventDefault(); toggle("equipment"); }}>
          <span className="gate-hub-icon"><IconHub kind="equipment" /></span>
          <div><strong>Your equipment</strong><span>Open to see instruments uploaded for sale</span></div>
        </a>
        {actor.can_people && (
          <Link className="gate-hub-card" href="/people">
            <span className="gate-hub-icon"><IconHub kind="people" /></span>
            <div><strong>People</strong><span>Who can use this institute</span></div>
          </Link>
        )}
        <a className={`gate-hub-card${open === "orders" ? " is-open" : ""}`} href="#orders" onClick={(event) => { event.preventDefault(); toggle("orders"); }}>
          <span className="gate-hub-icon"><IconHub kind="requests" /></span>
          <div><strong>Requests</strong><span>{orderCount(orders)}</span></div>
        </a>
        {actor.can_review && (
          <Link className="gate-hub-card" href="/approvals">
            <span className="gate-hub-icon"><IconHub kind="approvals" /></span>
            <div><strong>Approvals</strong><span>Parts other institutes asked of you</span></div>
          </Link>
        )}
        {actor.can_review && (
          <Link className="gate-hub-card" href="/admin">
            <span className="gate-hub-icon"><IconHub kind="figures" /></span>
            <div><strong>Figures</strong><span>Listings, asks, and request counts</span></div>
          </Link>
        )}
      </nav>
      {notice && <p className="gate-notice">{notice}</p>}
      {error && <p className="gate-error">{error}</p>}

      <section className="gate-section" id="equipment">
        <button className="gate-fold" type="button" aria-expanded={open === "equipment"} onClick={() => toggle("equipment")}>
          Your institute equipment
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
                    <span className="gate-badge">{badge}</span>
                  </div>
                  <h3>{item.equipment_name}</h3>
                  <p>{item.original_brand} {item.original_model}</p>
                  <p>Serial {item.serial_number}</p>
                  <p>{item.parts.map((part) => `${part.part_name} (${part.condition_code}${part.offered ? ", offered" : ""}${part.offered && part.price_inr ? `, ₹${Number(part.price_inr).toLocaleString("en-IN")}` : ""})`).join(", ")}</p>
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

      <section className="gate-section" id="orders">
        <button className="gate-fold" type="button" aria-expanded={open === "orders"} onClick={() => toggle("orders")}>
          Requests
          <span>{open === "orders" ? "Hide" : orderCount(orders)}</span>
        </button>
        {open === "orders" && orders.length === 0 && <p className="gate-quiet">No requests yet.</p>}
        {open === "orders" && orders.length > 0 && (
          <div className="gate-cards">
            {orders.map((row) => (
              <Link key={row.id} className="gate-card" href={`/requests/${row.id}`}>
                <p className="gate-kicker">{row.code} · {row.label}</p>
                <h3>{row.spare_part_name}</h3>
                <p>Your {row.own_equipment_name} · asked of {row.owner_name}</p>
              </Link>
            ))}
          </div>
        )}
      </section>
    </>
  );
}
