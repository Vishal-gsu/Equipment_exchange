"use client";

import { useEffect, useState } from "react";

const STORAGE_KEY = "equip_theme";

function readTheme() {
  if (typeof document === "undefined") return "light";
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export default function ThemeToggle() {
  const [theme, setTheme] = useState("light");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setTheme(readTheme());
    setMounted(true);

    function sync() {
      setTheme(readTheme());
    }
    window.addEventListener("equip-theme", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("equip-theme", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  function toggle() {
    const next = readTheme() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      window.localStorage.setItem(STORAGE_KEY, next);
    } catch {}
    setTheme(next);
    window.dispatchEvent(new Event("equip-theme"));
  }

  const label = mounted && theme === "dark" ? "Switch to light mode" : "Switch to dark mode";

  return (
    <button
      type="button"
      className="gate-theme-btn"
      onClick={toggle}
      aria-label={label}
      title={label}
    >
      <svg className="ee-icon-moon" width="17" height="17" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path
          d="M15.8 12.6A6.5 6.5 0 0 1 7.4 4.2a6.6 6.6 0 1 0 8.4 8.4Z"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinejoin="round"
        />
      </svg>
      <svg className="ee-icon-sun" width="17" height="17" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <circle cx="10" cy="10" r="3.4" stroke="currentColor" strokeWidth="1.8" />
        <path
          d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M15.3 4.7l-1.4 1.4M6.1 13.9l-1.4 1.4"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
        />
      </svg>
    </button>
  );
}
