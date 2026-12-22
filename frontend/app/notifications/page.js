"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "../../lib/api";

export default function NotificationsPage() {
  const router = useRouter();
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/notifications")
      .then((data) => setItems(data.items || []))
      .catch((reason) => setError(reason.message));
  }, []);

  async function open(item) {
    await api(`/api/notifications/${item.id}/read`, { method: "POST" }).catch(() => {});
    router.push(item.href);
  }

  return (
    <>
      <h1>Notices</h1>
      <p className="gate-lead">Each notice opens the page it belongs to.</p>
      {error && <p className="gate-error">{error}</p>}
      {items && items.length === 0 && <p className="gate-quiet">Nothing new.</p>}
      {(items || []).map((item) => (
        <button
          key={item.id}
          type="button"
          className={`gate-notice${item.read ? "" : " is-unread"}`}
          onClick={() => open(item)}
        >
          <strong>{item.title}</strong>
          {item.body && <span>{item.body}</span>}
        </button>
      ))}
    </>
  );
}
