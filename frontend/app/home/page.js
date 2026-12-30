"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { IconSearch, IconShield } from "../../components/BrandSvg";
import {
  AskedCard,
  buildQueryHref,
  CarouselRow,
  collectCategories,
  ListedCard,
  NeedCard,
  matchesFilter,
} from "../../components/DirectoryCards";
import { api } from "../../lib/api";

export default function HomePage() {
  const router = useRouter();
  const [actor, setActor] = useState(undefined);
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [rows, setRows] = useState(null);
  const [needs, setNeeds] = useState([]);
  const [board, setBoard] = useState([]);
  const [figures, setFigures] = useState(null);
  const [removing, setRemoving] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/me").then((data) => setActor(data.actor)).catch(() => setActor(null));
  }, []);

  useEffect(() => {
    if (actor === null) router.replace("/");
  }, [actor, router]);

  useEffect(() => {
    if (!actor?.roles?.length) return;
    setError("");
    api("/api/directory").then(setRows).catch((reason) => setError(reason.message));
    api("/api/needs").then(setNeeds).catch(() => setNeeds([]));
    api("/api/matches").then(setBoard).catch(() => setBoard([]));
    if (actor.can_review) api("/api/admin/summary").then(setFigures).catch(() => setFigures(null));
  }, [actor]);

  const needle = q.trim().toLowerCase();
  const listed = useMemo(
    () => (rows || []).filter((item) => matchesFilter(item, needle, category)),
    [rows, needle, category],
  );
  const asked = useMemo(
    () => needs.filter((item) => matchesFilter(item, needle, category)),
    [needs, needle, category],
  );
  const categories = useMemo(() => collectCategories(rows, needs), [rows, needs]);
  const matchPreview = board.slice(0, 6);

  async function removeNeed(need) {
    setRemoving(need.id);
    setError("");
    try {
      await api(`/api/needs/${need.id}/withdraw`, { method: "POST" });
      setBoard(await api("/api/matches"));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setRemoving(0);
    }
  }

  if (!actor) return <p className="gate-quiet">Loading…</p>;

  if (!actor.roles.length) {
    return (
      <>
        <h1>You are signed in as {actor.display_name}.</h1>
        <p className="gate-lead">You are at {actor.institution_name}. You do not have a duty yet, so this page is all that opens.</p>
      </>
    );
  }

  const directoryHref = buildQueryHref("/directory", q, category);
  const askedHref = buildQueryHref("/asked-for", q, category);
  const countLine = rows === null
    ? "Loading the exchange…"
    : `${listed.length} listed, ${asked.length} asked for.`;

  return (
    <>
      <div className="gate-home-hero">
        <div>
          <h1>{countLine}</h1>
          <p className="gate-lead">
            {actor.institution_name}. Browse horizontal highlights below or open each full directory.
          </p>
        </div>
        <div className="gate-home-stats">
          <span className="gate-stat-pill">
            <IconShield size={15} />
            <span>Match does not certify fit or safety</span>
          </span>
          <Link className="gate-stat-pill" href={directoryHref}>
            <span>{listed.length} Listed</span>
          </Link>
          <Link className="gate-stat-pill" href={askedHref}>
            <span>{asked.length} Asked for</span>
          </Link>
          {actor.can_review && <Link className="gate-stat-pill" href="/admin">Figures</Link>}
          {actor.can_operate && <Link className="gate-stat-pill" href="/operator">Portal listings</Link>}
        </div>
      </div>

      {figures && (
        <div className="gate-kpis">
          <article><strong>{figures.institute.listed_instruments}</strong><span>Listed instruments</span></article>
          <article><strong>{figures.institute.open_spare_asks}</strong><span>Open spare asks</span></article>
          <article><strong>{figures.institute.requests_sent.requested}</strong><span>Requested</span></article>
          <article><strong>{figures.institute.requests_sent.waiting}</strong><span>Waiting</span></article>
          <article><strong>{figures.institute.requests_sent.accepted}</strong><span>Accepted</span></article>
          <article><strong>{figures.institute.requests_sent.chosen}</strong><span>Chosen</span></article>
          <article><strong>{figures.institute.requests_sent.refused}</strong><span>Refused</span></article>
          <article><strong>{figures.institute.requests_sent.expired}</strong><span>Expired</span></article>
          <article><strong>{figures.institute.requests_sent.handed_over}</strong><span>Handed over</span></article>
        </div>
      )}

      {error && <p className="gate-error">{error}</p>}

      <form onSubmit={(event) => event.preventDefault()}>
        <div className="gate-search">
          <input
            id="directory-search"
            aria-label="Search name, manufacturer, model, or part"
            placeholder="Search equipment, manufacturer, model, or part"
            value={q}
            onChange={(event) => setQ(event.target.value)}
          />
          <select
            aria-label="Category"
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            <option value="">All categories</option>
            {categories.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
          {(q || category) && (
            <button
              className="gate-line"
              type="button"
              onClick={() => {
                setQ("");
                setCategory("");
              }}
            >
              Reset
            </button>
          )}
          <button className="gate-solid" type="submit">
            <IconSearch size={15} />
            <span>Search</span>
          </button>
        </div>
      </form>

      <CarouselRow
        title="Matches"
        subtitle={
          board.length
            ? `${matchPreview.length} of ${board.length} spares you asked for`
            : "Spares you asked for, and how many institutes have them"
        }
        seeMoreHref="/match"
        seeMoreLabel="See more"
        totalCount={board.length}
        isEmpty={board.length === 0}
        emptyLabel="Ask for a spare. The instrument and the spare show here, with the number of institutes that have it."
      >
        {matchPreview.map((need) => (
          <NeedCard
            key={need.id}
            need={need}
            rail
            removing={removing === need.id}
            onRemove={removeNeed}
          />
        ))}
      </CarouselRow>

      <CarouselRow
        title="Listed instruments"
        subtitle={`${listed.length} from other institutes — click See more for the full directory`}
        seeMoreHref={directoryHref}
        seeMoreLabel="See more"
        totalCount={listed.length}
        isEmpty={Boolean(rows && listed.length === 0)}
        emptyLabel="No listed instruments match your filter yet."
      >
        {listed.map((item) => (
          <ListedCard key={item.id} item={item} rail />
        ))}
      </CarouselRow>

      <CarouselRow
        title="Asked for"
        subtitle={`${asked.length} open spare requests from other institutes — click See more for the full list`}
        seeMoreHref={askedHref}
        seeMoreLabel="See more"
        totalCount={asked.length}
        isEmpty={asked.length === 0}
        emptyLabel="No open spare requests match your filter right now."
      >
        {asked.map((item) => (
          <AskedCard key={item.id} item={item} rail />
        ))}
      </CarouselRow>
    </>
  );
}
