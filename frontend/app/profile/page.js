"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { CategoryArtwork, IconEmpty, IconHub } from "../../components/BrandSvg";
import { requestCountLine } from "../../components/DirectoryCards";
import { api, fileUrl } from "../../lib/api";

function orderCount(rows) {
  return requestCountLine(rows);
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
  const router = useRouter();
  const [actor, setActor] = useState(undefined);
  const [bands, setBands] = useState(null);
  const [orders, setOrders] = useState([]);
  const [incoming, setIncoming] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [panel, setPanel] = useState("equipment");
  const [picked, setPicked] = useState(0);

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

  useEffect(() => {
    if (actor === null) router.replace("/login");
  }, [actor, router]);

  const equipment = useMemo(() => {
    if (!bands) return [];
    return BANDS.flatMap(([key, title, badge]) => (bands[key] || []).map((item) => ({ ...item, band: key, bandTitle: title, badge })));
  }, [bands]);

  useEffect(() => {
    if (!picked && equipment.length) setPicked(equipment[0].id);
    if (picked && equipment.length && !equipment.some((item) => item.id === picked)) setPicked(equipment[0].id);
  }, [equipment, picked]);

  const selected = equipment.find((item) => item.id === picked) || null;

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

  if (actor === undefined || actor === null || (actor?.roles?.length && !bands && !error)) return <p className="gate-quiet">Loading…</p>;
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
    <div className="gate-profile-desk">
      <aside className="gate-profile-rail">
        <p className="gate-kicker">Institute desk</p>
        <h1>Profile</h1>
        <p className="gate-lead">{actor.display_name}</p>
        <p className="gate-quiet">{actor.institution_name}{actor.city ? ` · ${actor.city}` : ""}</p>
        {actor.position && <p className="gate-quiet">{actor.position}</p>}
        <p className="gate-quiet">{actor.has_id_card ? "ID card is stored with this account." : "No ID card is stored with this account yet."}</p>
        <nav className="gate-profile-nav" aria-label="Profile sections">
          <button type="button" className={panel === "institute" ? "is-on" : ""} onClick={() => setPanel("institute")}>
            <IconHub kind="people" /> Institute
          </button>
          <button type="button" className={panel === "equipment" ? "is-on" : ""} onClick={() => setPanel("equipment")}>
            <IconHub kind="equipment" /> Equipment
          </button>
          <button type="button" className={panel === "sent" ? "is-on" : ""} onClick={() => setPanel("sent")}>
            <IconHub kind="requests" /> Requests sent
          </button>
          {actor.can_review && (
            <button type="button" className={panel === "received" ? "is-on" : ""} onClick={() => setPanel("received")}>
              <IconHub kind="approvals" /> Requests received
            </button>
          )}
          {actor.can_people && <Link href="/people"><IconHub kind="people" /> People</Link>}
          {actor.can_review && <Link href="/admin"><IconHub kind="figures" /> Figures</Link>}
          {actor.can_operate && <Link href="/operator"><IconHub kind="figures" /> Portal listings</Link>}
        </nav>
      </aside>

      <section className="gate-profile-panel">
        {notice && <p className="gate-notice">{notice}</p>}
        {error && <p className="gate-error">{error}</p>}

        {panel === "institute" && (
          <>
            <h2>Institute</h2>
            <p>{actor.institution_name}{actor.position ? ` · ${actor.position}` : ""}{actor.city ? ` · ${actor.city}` : ""}</p>
            {actor.has_id_card ? (
              <p><a href="/api/me/id-card">Open the stored ID card</a></p>
            ) : (
              <p className="gate-quiet">Register stores an ID card with the account.</p>
            )}
          </>
        )}

        {panel === "equipment" && (
          <>
            <h2>Equipment</h2>
            <p className="gate-quiet">Choose an instrument. Its actions stay on this bar.</p>
            {selected && (
              <div className="gate-profile-actions">
                <div>
                  <strong>{selected.equipment_name}</strong>
                  <span>{selected.original_brand} {selected.original_model}</span>
                </div>
                <div className="gate-row-actions">
                  <Link className="gate-line" href={`/equipment/${selected.id}`}>Edit</Link>
                  {selected.can_offer && <button className="gate-solid" type="button" onClick={() => act(selected.id, "offer")}>Add to the directory</button>}
                  {selected.can_publish && <button className="gate-solid" type="button" onClick={() => act(selected.id, "publish")}>List in directory</button>}
                  {selected.can_withdraw && <button className="gate-line gate-line-danger" type="button" onClick={() => act(selected.id, "withdraw")}>Remove</button>}
                  {selected.can_restore && <button className="gate-solid" type="button" onClick={() => act(selected.id, "restore")}>List again</button>}
                </div>
              </div>
            )}
            {equipment.length === 0 && (
              <div className="gate-empty">
                <IconEmpty size={32} />
                <p className="gate-quiet">Nothing is recorded yet.</p>
              </div>
            )}
            <div className="gate-profile-list">
              {equipment.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`gate-profile-row${item.id === picked ? " is-on" : ""}`}
                  onClick={() => setPicked(item.id)}
                >
                  {item.image_id ? (
                    <img className="gate-profile-thumb" src={fileUrl(item.image_id)} alt="" />
                  ) : (
                    <CategoryArtwork category={item.category_name} compact />
                  )}
                  <span>
                    <strong>{item.equipment_name}</strong>
                    <em>{item.original_brand} {item.original_model} · Serial {item.serial_number}</em>
                    <em>{item.review_status === "refused" ? "Not listed" : item.review_status === "held" ? "Held" : item.review_status === "pending" ? "Waiting for review" : item.badge}</em>
                  </span>
                </button>
              ))}
            </div>
          </>
        )}

        {panel === "sent" && (
          <>
            <h2>Requests sent</h2>
            <p className="gate-quiet">{orderCount(orders)}</p>
            {orders.length === 0 && <p className="gate-quiet">No requests yet.</p>}
            {sentGroups.map((group) => (
              <div key={group.name}>
                <h3 className="gate-band-head">{group.name}</h3>
                <div className="gate-profile-list">
                  {group.rows.map((row) => (
                    <Link key={row.id} className="gate-profile-row" href={`/requests/${row.id}`}>
                      <span>
                        <strong>{row.spare_part_name}</strong>
                        <em>{row.code} · {row.label}</em>
                        <em>Asked of {row.owner_name}</em>
                      </span>
                    </Link>
                  ))}
                </div>
              </div>
            ))}
          </>
        )}

        {panel === "received" && actor.can_review && (
          <>
            <h2>Requests received</h2>
            <p className="gate-quiet">{orderCount(incoming)}</p>
            {incoming.length === 0 && <p className="gate-quiet">No requests yet.</p>}
            {receivedGroups.map((group) => (
              <div key={group.name}>
                <h3 className="gate-band-head">{group.name}</h3>
                <div className="gate-profile-list">
                  {group.rows.map((row) => (
                    <Link key={row.id} className="gate-profile-row" href="/approvals">
                      <span>
                        <strong>{row.spare_part_name}</strong>
                        <em>{row.code} · {row.label}</em>
                        <em>Asked by {row.requester_institution}</em>
                      </span>
                    </Link>
                  ))}
                </div>
              </div>
            ))}
          </>
        )}
      </section>
    </div>
  );
}
