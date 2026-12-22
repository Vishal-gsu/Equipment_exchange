"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { IconArrowLeft, IconEmpty, IconSearch } from "../../components/BrandSvg";
import {
  AskedCard,
  collectCategories,
  DirectoryPager,
  matchesFilter,
} from "../../components/DirectoryCards";
import { api } from "../../lib/api";

const PAGE_SIZE = 9;

function AskedForContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [actor, setActor] = useState(undefined);
  const [q, setQ] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "");
  const [page, setPage] = useState(1);
  const [needs, setNeeds] = useState(null);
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
    api("/api/needs").then(setNeeds).catch((reason) => setError(reason.message));
  }, [actor]);

  const needle = q.trim().toLowerCase();
  const asked = useMemo(
    () => (needs || []).filter((item) => matchesFilter(item, needle, category)),
    [needs, needle, category],
  );
  const categories = useMemo(() => collectCategories([], needs || []), [needs]);

  if (!actor) return <p className="gate-quiet">Loading…</p>;

  if (!actor.roles.length) {
    return (
      <>
        <h1>You are signed in as {actor.display_name}.</h1>
        <p className="gate-lead">You are at {actor.institution_name}. You do not have a duty yet, so this page is all that opens.</p>
      </>
    );
  }

  const slice = asked.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <>
      <div className="gate-page-head">
        <div>
          <p className="gate-kicker">Open spare needs</p>
          <h1>Parts asked for ({asked.length})</h1>
          <p className="gate-lead">
            Spare parts requested by other institutes. If your lab holds a matching model, record it with Sell a spare.
          </p>
        </div>
        <div className="gate-row-actions">
          <Link className="gate-line" href="/home">
            <IconArrowLeft size={15} />
            <span>Back to Home</span>
          </Link>
          <Link className="gate-solid" href="/directory">View directory</Link>
        </div>
      </div>

      {error && <p className="gate-error">{error}</p>}

      <form onSubmit={(event) => event.preventDefault()}>
        <div className="gate-search">
          <input
            id="asked-for-search"
            aria-label="Search asked-for spares"
            placeholder="Search part, instrument, manufacturer, or model"
            value={q}
            onChange={(event) => {
              setQ(event.target.value);
              setPage(1);
            }}
          />
          <select
            aria-label="Filter category"
            value={category}
            onChange={(event) => {
              setCategory(event.target.value);
              setPage(1);
            }}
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
                setPage(1);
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

      {needs && asked.length === 0 ? (
        <div className="gate-empty">
          <IconEmpty size={36} />
          <p className="gate-quiet">No open parts from other institutes match your search.</p>
        </div>
      ) : (
        <div className="gate-directory-grid">
          {slice.map((item) => (
            <AskedCard key={item.id} item={item} />
          ))}
        </div>
      )}

      <DirectoryPager page={page} total={asked.length} pageSize={PAGE_SIZE} onPage={setPage} />
    </>
  );
}

export default function AskedForPage() {
  return (
    <Suspense fallback={<p className="gate-quiet">Loading…</p>}>
      <AskedForContent />
    </Suspense>
  );
}
