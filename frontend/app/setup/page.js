"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function SetupPage() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/register");
  }, [router]);
  return <p className="gate-quiet">Opening register…</p>;
}
