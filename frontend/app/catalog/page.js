"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "../../lib/api";

export default function CatalogPage() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/catalog/table")
      .then(setRows)
      .catch((reason) => setError(reason.message));
  }, []);

  return (
    <>
      <h1>Catalog</h1>
      <p className="gate-lead">
        Category, then the instrument, then the spare parts. Sell and buy use this same list.
      </p>
      <p className="gate-links">
        <Link href="/sell">Sell a spare</Link>
        <Link href="/buy">Buy a spare</Link>
        <Link href="/match">Match a spare</Link>
      </p>
      {error && <p className="gate-error">{error}</p>}
      {rows && rows.length === 0 && <p className="gate-quiet">The catalog is empty.</p>}
      {rows && rows.length > 0 && (
        <div className="gate-table-wrap">
          <table className="gate-table">
            <thead>
              <tr>
                <th>Category</th>
                <th>Instrument</th>
                <th>Spare parts</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.catalog_model_id}>
                  <td>{row.category}</td>
                  <td>{row.equipment}</td>
                  <td>{row.parts.map((part) => part.part_name).join(", ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
