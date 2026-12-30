"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function JoinPage() {
  const router = useRouter();

  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token") || "";
    router.replace(token ? `/register?invite=${encodeURIComponent(token)}` : "/register");
  }, [router]);

  return <p className="gate-quiet">Opening Register…</p>;
}
