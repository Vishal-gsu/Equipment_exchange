"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { IconArrowLeft, IconEmpty, IconSearch } from "../../components/BrandSvg";
import {
  collectCategories,
  DirectoryPager,
  ListedCard,
  matchesFilter,
} from "../../components/DirectoryCards";
import { api } from "../../lib/api";

const PAGE_SIZE = 9;

function DirectoryContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [actor, setActor] = useState(undefined);
  const [q, setQ] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "");
  const [page, setPage] = useState(1);
  const [rows, setRows] = useState(null);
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
  }, [actor]);

  const needle = q.trim().toLowerCase();
  const listed = useMemo(
    () => (rows || []).filter((item) => matchesFilter(item, needle, category)),
    [rows, needle, category],
  );
  const categories = useMemo(() => collectCategories(rows, []), [rows]);

  if (!actor) return <p className="gate-quiet">Loading…</p>;

  if (!actor.roles.length) {
    return (
      <>
        <h1>You are signed in as {actor.display_name}.</h1>
        <p className="gate-lead">You are at {actor.institution_name}. You do not have a duty yet, so this page is all that opens.</p>
      </>
    );
  }

  const slice = listed.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <>
      <div className="gate-page-head">
        <div>
          <p className="gate-kicker">Directory</p>
          <h1>Listed instruments ({listed.length})</h1>
          <p className="gate-lead">
            Instruments offered by other institutes. A match says the instrument and the part look the same. It does not certify fit or safety.
          </p>
        </div>
        <div className="gate-row-actions">
          <Link className="gate-line" href="/home">
            <IconArrowLeft size={15} />
            <span>Back to Home</span>
          </Link>
          <Link className="gate-solid" href="/asked-for">View asked for</Link>
        </div>
      </div>

      {error && <p className="gate-error">{error}</p>}

      <form onSubmit={(event) => event.preventDefault()}>
        <div className="gate-search">
          <input
            id="full-directory-search"
            aria-label="Search listed instruments"
            placeholder="Search equipment, manufacturer, model, or part"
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

      {rows && listed.length === 0 ? (
        <div className="gate-empty">
          <IconEmpty size={36} />
          <p className="gate-quiet">No listed instruments match your search.</p>
        </div>
      ) : (
        <div className="gate-directory-grid">
          {slice.map((item) => (
            <ListedCard key={item.id} item={item} />
          ))}
        </div>
      )}

      <DirectoryPager page={page} total={listed.length} pageSize={PAGE_SIZE} onPage={setPage} />
    </>
  );
}

export default function DirectoryPage() {
  return (
    <Suspense fallback={<p className="gate-quiet">Loading…</p>}>
      <DirectoryContent />
    </Suspense>
  );
}
