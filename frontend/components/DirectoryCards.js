"use client";

import Link from "next/link";
import { useRef } from "react";
import {
  CategoryArtwork,
  IconArrowRight,
  IconChevronLeft,
  IconChevronRight,
  IconEmpty,
} from "./BrandSvg";
import { fileUrl } from "../lib/api";

export function matchesFilter(item, needle, category) {
  if (category && item.category_name !== category) return false;
  if (!needle) return true;
  return [
    item.equipment_name,
    item.original_brand,
    item.original_model,
    item.part_name,
    item.institution_name,
    item.category_name,
    ...(item.parts || []).map((part) => part.part_name),
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase()
    .includes(needle);
}

export function buildQueryHref(basePath, q, category) {
  const params = new URLSearchParams();
  if (q && q.trim()) params.set("q", q.trim());
  if (category) params.set("category", category);
  const query = params.toString();
  return query ? `${basePath}?${query}` : basePath;
}

export function collectCategories(rows = [], needs = []) {
  const names = new Set();
  (rows || []).forEach((item) => item.category_name && names.add(item.category_name));
  (needs || []).forEach((item) => item.category_name && names.add(item.category_name));
  return [...names].sort();
}

export function ListedCard({ item, rail = false }) {
  const cardClass = rail ? "gate-card gate-rail-card" : "gate-card";
  const parts = (item.parts || []).slice(0, 3);
  const extraParts = Math.max(0, (item.parts || []).length - parts.length);

  return (
    <Link href={`/directory/${item.id}`} className={cardClass}>
      {item.image_id ? (
        <img className="gate-shot" src={fileUrl(item.image_id)} alt={item.equipment_name} />
      ) : (
        <CategoryArtwork category={item.category_name} />
      )}
      <p className="gate-kicker">{item.institution_name}</p>
      <h3>{item.equipment_name}</h3>
      <p>{item.original_brand} {item.original_model}</p>
      {parts.length > 0 && (
        <div className="gate-badge-row">
          {parts.map((part, idx) => (
            <span key={`${part.part_name}-${idx}`} className="gate-badge">
              {part.part_name}{part.offered !== false && part.price_inr ? ` · ₹${Number(part.price_inr).toLocaleString("en-IN")}` : ""}
            </span>
          ))}
          {extraParts > 0 && <span className="gate-badge">+{extraParts} more</span>}
        </div>
      )}
    </Link>
  );
}

export function MatchOffer({ item, rail = false, busy = false, onRequest, onChoose }) {
  const cardClass = rail ? "gate-card gate-rail-card" : "gate-card";
  const price = item.price_inr ? `₹${Number(item.price_inr).toLocaleString("en-IN")}` : "";
  const missing = item.missing_fields || [];
  const possible = item.source === "possible" || item.needs_technical_check;

  return (
    <article className={cardClass}>
      {item.image_id ? (
        <img className="gate-shot" src={fileUrl(item.image_id)} alt={item.equipment_name} />
      ) : (
        <CategoryArtwork category={item.category_name} compact />
      )}
      <p className="gate-kicker">{item.institution_name}</p>
      <h3><Link href={`/match/${item.need_id}`}>{item.equipment_name}</Link></h3>
      <p>{item.original_brand} {item.original_model}</p>
      {item.asked_equipment ? <p className="gate-quiet">For your {item.asked_part} on {item.asked_equipment}</p> : null}
      <div className="gate-badge-row">
        <span className="gate-badge gate-badge-accent">{item.part_name}{item.offer_kind === "donate" ? " · Donated" : price ? ` · ${price}` : ""}</span>
        {item.match_label ? <span className="gate-badge">{item.match_label}</span> : null}
        {possible ? <span className="gate-badge">Needs a technical check</span> : null}
        {item.request_label && item.request_label !== "Request" ? <span className="gate-badge">{item.request_label}</span> : null}
      </div>
      {possible ? <p className="gate-quiet">Same spare name on a different instrument. This is not an exact match.</p> : null}
      {missing.length > 0 ? <p className="gate-quiet">Not recorded: {missing.join(", ")}.</p> : null}
      {item.request_status === "approved" || item.request_status === "chosen" || item.request_status === "handed_over" ? (
        <p className="gate-quiet">
          {item.city ? `${item.city}. ` : ""}
          {item.request_code}
          {(item.contact || []).map((person) => ` · ${person.display_name} · ${person.email}${person.phone ? ` · ${person.phone}` : ""}`).join("")}
          {item.request_status === "handed_over" ? " · Handover confirmed" : " · Contact permission, not a completed transfer"}
        </p>
      ) : null}
      {item.request_status === "expired" ? (
        <p className="gate-quiet">This request expired after 14 days with no reply.</p>
      ) : null}
      {item.decision_note && (item.request_status === "refused" || item.request_status === "home_refused") ? (
        <p className="gate-quiet">{item.decision_note}</p>
      ) : null}
      <div className="gate-row-actions">
        {(!item.request_status || item.request_status === "refused" || item.request_status === "home_refused" || item.request_status === "closed" || item.request_status === "expired") && onRequest ? (
          <button className="gate-solid" type="button" disabled={busy} onClick={() => onRequest(item)}>
            Request this spare
          </button>
        ) : (
          <button className="gate-solid" type="button" disabled>
            {item.request_label || "Waiting"}
          </button>
        )}
        {item.can_choose && onChoose ? (
          <button className="gate-line" type="button" onClick={() => onChoose(item)}>We will take this part</button>
        ) : null}
        <Link className="gate-line" href={`/match/${item.need_id}`}>All institutes</Link>
      </div>
    </article>
  );
}

export function AskedCard({ item, rail = false }) {
  const cardClass = rail ? "gate-card gate-rail-card" : "gate-card";

  return (
    <article className={cardClass}>
      <CategoryArtwork category={item.category_name} compact />
      <p className="gate-kicker">{item.institution_name}</p>
      <h3>{item.part_name}</h3>
      <p>{item.equipment_name}</p>
      <p>{item.original_brand} {item.original_model}</p>
      <div className="gate-badge-row">
        <span className="gate-badge gate-badge-accent">Asked for</span>
        {item.category_name && <span className="gate-badge">{item.category_name}</span>}
      </div>
      <div className="gate-row-actions">
        <Link className="gate-line" href="/sell">
          <span>Offer spare</span>
          <IconArrowRight size={14} />
        </Link>
      </div>
    </article>
  );
}

export function needCountLine(count, possibleCount = 0) {
  const exact = !count
    ? "No exact match yet."
    : count === 1
      ? "1 exact match."
      : `${count} exact matches.`;
  if (!possibleCount) return count ? exact : "No other institute has listed this spare yet.";
  const possible = possibleCount === 1
    ? "1 possible match needs a technical check."
    : `${possibleCount} possible matches need a technical check.`;
  return `${exact} ${possible}`;
}

export function requestCountLine(rows) {
  const requested = rows.length;
  const waiting = rows.filter((row) => row.status === "institute" || row.status === "requested").length;
  const accepted = rows.filter((row) => row.status === "approved").length;
  const chosen = rows.filter((row) => row.status === "chosen").length;
  const refused = rows.filter((row) => row.status === "refused" || row.status === "home_refused").length;
  const expired = rows.filter((row) => row.status === "expired").length;
  const handedOver = rows.filter((row) => row.status === "handed_over").length;
  if (!requested) return "None yet";
  return `${requested} requested · ${waiting} waiting · ${accepted} accepted · ${chosen} chosen · ${refused} refused · ${expired} expired · ${handedOver} handed over`;
}

export function NeedCard({ need, rail = false, active = false, removing = false, onRemove }) {
  const className = `${rail ? "gate-card gate-rail-card" : "gate-card"}${active ? " is-active" : ""}`;
  return (
    <article className={className}>
      <Link href={`/match/${need.id}`} className="gate-card-link">
        {need.image_id ? (
          <img className="gate-shot" src={fileUrl(need.image_id)} alt={need.equipment_name} />
        ) : (
          <CategoryArtwork category={need.category_name} compact />
        )}
        <p className="gate-kicker">{need.part_name}</p>
        <h3>{need.equipment_name}</h3>
        <p>{need.original_brand} {need.original_model}</p>
        <div className="gate-need-kpis">
          <span><strong>{need.institute_count ?? 0}</strong> institutes match</span>
          <span><strong>{need.request_sent ?? 0}</strong> requests sent</span>
          <span><strong>{need.request_accepted ?? 0}</strong> accepted</span>
        </div>
        <p className="gate-quiet">{needCountLine(need.match_count, need.possible_count)}</p>
      </Link>
      {onRemove && (
        <div className="gate-row-actions">
          <button className="gate-line gate-line-danger" type="button" disabled={removing} onClick={() => onRemove(need)}>
            Remove request
          </button>
        </div>
      )}
    </article>
  );
}

export function CarouselRow({
  title,
  subtitle,
  seeMoreHref,
  seeMoreLabel = "See more",
  totalCount,
  isEmpty,
  emptyLabel,
  children,
}) {
  const railRef = useRef(null);

  function nudge(direction) {
    if (!railRef.current) return;
    railRef.current.scrollBy({ left: direction * 320, behavior: "smooth" });
  }

  return (
    <section className="gate-rail-section" aria-label={title}>
      <div className="gate-rail-head">
        <div>
          <h2>{title}</h2>
          <p className="gate-quiet">{subtitle}</p>
        </div>
        <div className="gate-rail-controls">
          {!isEmpty && (
            <>
              <button
                type="button"
                className="gate-rail-arrow"
                aria-label={`Scroll ${title} left`}
                onClick={() => nudge(-1)}
              >
                <IconChevronLeft size={16} />
              </button>
              <button
                type="button"
                className="gate-rail-arrow"
                aria-label={`Scroll ${title} right`}
                onClick={() => nudge(1)}
              >
                <IconChevronRight size={16} />
              </button>
            </>
          )}
          <Link className="gate-see-more" href={seeMoreHref}>
            <span>{seeMoreLabel}</span>
            <IconArrowRight size={15} />
          </Link>
        </div>
      </div>

      {isEmpty ? (
        <div className="gate-empty">
          <IconEmpty size={32} />
          <p className="gate-quiet">{emptyLabel}</p>
        </div>
      ) : (
        <div className="gate-rail" ref={railRef}>
          {children}
          <Link className="gate-rail-end" href={seeMoreHref}>
            <IconArrowRight size={20} />
            <span>See all {totalCount}</span>
          </Link>
        </div>
      )}
    </section>
  );
}

export function DirectoryPager({ page, total, pageSize = 9, onPage }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (total <= pageSize) return null;

  return (
    <div className="gate-pager">
      <button
        className="gate-line"
        type="button"
        disabled={page <= 1}
        onClick={() => onPage(page - 1)}
      >
        <IconChevronLeft size={15} />
        <span>Previous</span>
      </button>
      <span>{page} of {pages}</span>
      <button
        className="gate-line"
        type="button"
        disabled={page >= pages}
        onClick={() => onPage(page + 1)}
      >
        <span>Next</span>
        <IconChevronRight size={15} />
      </button>
    </div>
  );
}
