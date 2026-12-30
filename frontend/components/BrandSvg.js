"use client";

import { useId } from "react";

export function RePairMark({ size = 30, className = "rp-mark" }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 100 100"
      fill="none"
      aria-hidden="true"
    >
      {/* Top-right curved puzzle shoulder — Terracotta Copper */}
      <path
        d="M52 10H56C73.5 10 86 21 86 35.5C86 40.2 84.8 44.2 82.8 47.4H76.2A5.8 5.8 0 0 0 65 47.4H59.5C61.8 44.5 63.2 40.6 63.2 36.2C63.2 30.8 59.5 27.6 52 27.6V23.8A5.2 5.2 0 1 0 52 13.8V10Z"
        fill="var(--logo-copper, #b85431)"
      />
      {/* Lower-right R leg — Peacock Teal */}
      <path
        d="M66.2 50.8A4.4 4.4 0 0 0 75 50.8H81.6C78.4 56 73.6 59.9 67.4 62.2L86.8 90H65.2L49 65.4C56.2 63.6 61.6 58.2 63.8 50.8H66.2Z"
        fill="var(--logo-teal, #0d5c5c)"
      />
      {/* Precision teal bolt / pin extending into wrench jaw */}
      <circle cx="57" cy="49.5" r="4.6" fill="var(--logo-teal, #0d5c5c)" />
      <rect x="44.5" y="47.2" width="11" height="4.6" rx="2.3" fill="var(--logo-teal, #0d5c5c)" />
      <circle cx="57" cy="49.5" r="2" fill="var(--logo-cut, #f6f1e7)" />

      {/* Left vertical stem + top puzzle arm + wrench crossbar — Deep Slate Ink */}
      <path
        d="M15 15C15 12.2 17.2 10 20 10H49.4V15.4A3.8 3.8 0 1 1 49.4 22.6V27.6H34.5V39.2H39.5C43 39.2 46.1 40.9 48.1 43.6L42.8 46.6C41.8 45.2 40.2 44.3 38.4 44.3C35.3 44.3 32.8 46.6 32.8 49.5C32.8 52.4 35.3 54.7 38.4 54.7C40.2 54.7 41.8 53.8 42.8 52.4L48.1 55.4C46.1 58.1 43 59.8 39.5 59.8H34.5V87C34.5 88.7 33.2 90 31.5 90H18C16.3 90 15 88.7 15 87V15Z"
        fill="var(--logo-stem, #162328)"
      />
      {/* Open wrench jaw framing the teal pin */}
      <path
        d="M34.5 46.6H42.2A9.8 9.8 0 0 1 54.6 41.2L50.3 46.1H44.2V52.9H50.3L54.6 57.8A9.8 9.8 0 0 1 42.2 52.4H34.5V46.6Z"
        fill="var(--logo-stem, #162328)"
      />
    </svg>
  );
}

export function RePairWordmark({ height = 24 }) {
  const eClipId = useId();

  return (
    <svg
      className="rp-wordmark-svg"
      height={height}
      viewBox="0 0 202 60"
      fill="none"
      role="img"
      aria-label="RePair"
    >
      <defs>
        {/* Exact clip region over e's upper-right rim so Copper threads behind e with zero bump */}
        <clipPath id={eClipId}>
          <rect x="55" y="19" width="17" height="10.8" />
        </clipPath>
      </defs>

      {/* R (Deep Slate Ink) */}
      <path
        d="M4 50V12H20.8C29.8 12 35.2 16.8 35.2 24.4C35.2 30.2 31.9 34.1 26.4 35.5L36.4 50H27.2L18.2 36.4H12.4V50H4ZM12.4 29.8H20C24.5 29.8 26.8 27.8 26.8 24.4C26.8 21 24.5 19 20 19H12.4V29.8Z"
        fill="var(--logo-stem, #162328)"
      />

      {/* e (Deep Slate Ink — spacious closed eye) */}
      <path
        d="M55.2 50.8C45.3 50.8 38.8 44.3 38.8 35.1C38.8 26 45.3 19.6 54.9 19.6C64.7 19.6 70.9 26.1 70.9 35.2V37.6H46.8C47.5 42.1 50.8 44.8 55.5 44.8C59.2 44.8 62 43.3 64 41L69.7 45.1C66.4 48.9 61.5 50.8 55.2 50.8ZM47 33.8H63C62.2 28.6 59.3 25.4 54.9 25.4C50.6 25.4 47.6 28.6 47 33.8Z"
        fill="var(--logo-stem, #162328)"
      />

      {/* P (Peacock Teal — tightly paired next to e with generous hollow bowl) */}
      <path
        d="M90 50V12H107.1C116.6 12 122.5 17.1 122.5 24.8C122.5 32.5 116.6 37.6 107.1 37.6H98.4V50H90ZM98.4 30.8H106.3C111.4 30.8 114 28.4 114 24.8C114 21.2 111.4 18.8 106.3 18.8H98.4V30.8Z"
        fill="var(--logo-teal, #0d5c5c)"
      />

      {/* a, ı (copper dot), r (Peacock Teal) */}
      <path
        d="M136.5 50.8C129.7 50.8 125.1 47.1 125.1 41.8C125.1 36.2 129.6 33 137.9 32.5L145.9 32V30.7C145.9 27.6 143.8 25.8 139.8 25.8C136.1 25.8 133.9 27.2 133.2 29.5L126 28.4C127.3 22.9 132.4 20 140.1 20C148.7 20 153.7 23.9 153.7 30.8V50H146.3V45.8H146C144.1 48.9 140.7 50.8 136.5 50.8ZM138.7 44.8C142.9 44.8 146 42.2 146 38.6V36.8L139.3 37.3C135.1 37.6 133.1 39 133.1 41.4C133.1 43.5 135.3 44.8 138.7 44.8Z"
        fill="var(--logo-teal, #0d5c5c)"
      />
      <rect x="160.5" y="20.8" width="8.2" height="29.2" rx="2.2" fill="var(--logo-teal, #0d5c5c)" />
      <circle cx="164.6" cy="13.2" r="4.5" fill="var(--logo-copper, #b85431)" />
      <path
        d="M175.5 50V20.8H183.3V25.6H183.6C185.2 22 188.3 20.2 192.6 20.2C193.8 20.2 194.7 20.3 195.5 20.6V28.1C194.5 27.8 193.1 27.6 191.6 27.6C186.7 27.6 183.8 30.4 183.8 35.2V50H175.5Z"
        fill="var(--logo-teal, #0d5c5c)"
      />

      {/* Copper link (threads from inside e's closed eye -> out over e's right cheek) */}
      <rect
        x="57.5"
        y="24.6"
        width="24.5"
        height="8.2"
        rx="4.1"
        stroke="var(--logo-cut, #fcf9f4)"
        strokeWidth="4.6"
      />
      <rect
        x="57.5"
        y="24.6"
        width="24.5"
        height="8.2"
        rx="4.1"
        stroke="var(--logo-copper, #b85431)"
        strokeWidth="2.95"
      />

      {/* Exact clipped copy of e's upper-right rim in front of Copper's top rail (zero bump) */}
      <path
        d="M55.2 50.8C45.3 50.8 38.8 44.3 38.8 35.1C38.8 26 45.3 19.6 54.9 19.6C64.7 19.6 70.9 26.1 70.9 35.2V37.6H46.8C47.5 42.1 50.8 44.8 55.5 44.8C59.2 44.8 62 43.3 64 41L69.7 45.1C66.4 48.9 61.5 50.8 55.2 50.8ZM47 33.8H63C62.2 28.6 59.3 25.4 54.9 25.4C50.6 25.4 47.6 28.6 47 33.8Z"
        fill="var(--logo-stem, #162328)"
        clipPath={`url(#${eClipId})`}
      />

      {/* Teal link (interlocks with Copper -> loops around P's stem into P's closed bowl) */}
      <rect
        x="76.5"
        y="21.4"
        width="26.5"
        height="8.2"
        rx="4.1"
        stroke="var(--logo-cut, #fcf9f4)"
        strokeWidth="4.6"
      />
      <rect
        x="76.5"
        y="21.4"
        width="26.5"
        height="8.2"
        rx="4.1"
        stroke="var(--logo-teal, #0d5c5c)"
        strokeWidth="2.95"
      />

      {/* Exact P left vertical stem segment in front of Teal's bottom rail */}
      <rect x="90" y="25.5" width="8.4" height="11.5" fill="var(--logo-teal, #0d5c5c)" />

      {/* Interlock 1: Copper top-right passes IN FRONT of Teal left curve */}
      <path
        d="M72.5 24.6H77.9A4.1 4.1 0 0 1 82 28.7"
        stroke="var(--logo-cut, #fcf9f4)"
        strokeWidth="4.6"
        strokeLinecap="round"
      />
      <path
        d="M72.5 24.6H77.9A4.1 4.1 0 0 1 82 28.7"
        stroke="var(--logo-copper, #b85431)"
        strokeWidth="2.95"
        strokeLinecap="round"
      />

      {/* Interlock 2: Teal top rail passes IN FRONT of P's upper stem into P's closed bowl */}
      <path
        d="M86 21.4H98.9A4.1 4.1 0 0 1 103 25.5"
        stroke="var(--logo-cut, #fcf9f4)"
        strokeWidth="4.5"
        strokeLinecap="round"
      />
      <path
        d="M86 21.4H98.9A4.1 4.1 0 0 1 103 25.5"
        stroke="var(--logo-teal, #0d5c5c)"
        strokeWidth="2.95"
        strokeLinecap="round"
      />

      {/* Interlock 3: Teal bottom rail passes IN FRONT of Copper lower-right curve */}
      <path
        d="M78.5 29.6H84.5"
        stroke="var(--logo-cut, #fcf9f4)"
        strokeWidth="4.5"
        strokeLinecap="round"
      />
      <path
        d="M78.5 29.6H84.5"
        stroke="var(--logo-teal, #0d5c5c)"
        strokeWidth="2.95"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function BrandLogo({ variant = "dark", compact = false }) {
  const light = variant === "light";
  const size = compact ? 28 : 34;

  return (
    <span className={light ? "rp-brand rp-brand-light" : "rp-brand"}>
      <RePairMark size={size} />
      <RePairWordmark height={compact ? 25 : 29} />
    </span>
  );
}

export function ProblemIllustration({ index }) {
  if (index === 0) {
    return (
      <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <rect x="6" y="10" width="24" height="24" rx="5" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
        <rect x="11" y="15" width="14" height="8" rx="2" fill="var(--svg-accent)" />
        <path d="M13 19h4l1.5-2 2 4 1.5-2H23" stroke="var(--svg-screen-line)" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx="33" cy="13" r="6" fill="var(--svg-amber-bg)" stroke="var(--amber)" strokeWidth="1.8" />
        <path d="M33 10.5v3M33 15.5h.01" stroke="var(--amber)" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    );
  }
  if (index === 1) {
    return (
      <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <circle cx="21" cy="23" r="13" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
        <path d="M21 15v8l5.5 3.2" stroke="var(--svg-accent)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M16 7h10" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" />
        <path d="M32 10l4 3-4 3" stroke="var(--amber)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  return (
    <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
      <rect x="6" y="14" width="13" height="16" rx="3" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <rect x="25" y="14" width="13" height="16" rx="3" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <path d="M19 19c2.5-2.2 4.5-2.2 6 0" stroke="var(--amber)" strokeWidth="2" strokeLinecap="round" />
      <path d="M25 25c-2.5 2.2-4.5 2.2-6 0" stroke="var(--svg-accent)" strokeWidth="2" strokeLinecap="round" />
      <circle cx="12.5" cy="22" r="2.2" fill="var(--svg-accent)" />
      <circle cx="31.5" cy="22" r="2.2" fill="var(--amber)" />
    </svg>
  );
}

export function PathIllustration({ index }) {
  if (index === 0) {
    return (
      <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <rect x="6" y="11" width="22" height="22" rx="4" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
        <rect x="10" y="15" width="10" height="7" rx="1.5" fill="var(--svg-accent)" />
        <rect x="24" y="21" width="14" height="11" rx="3" fill="var(--svg-accent)" stroke="var(--svg-bg)" strokeWidth="1.6" />
        <circle cx="31" cy="26.5" r="2.7" stroke="var(--amber)" strokeWidth="1.7" />
      </svg>
    );
  }
  if (index === 1) {
    return (
      <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <rect x="7" y="9" width="22" height="26" rx="4" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
        <path d="M12 16h12M12 21h7" stroke="var(--soft)" strokeWidth="1.8" strokeLinecap="round" />
        <circle cx="26" cy="26" r="7" fill="var(--svg-bg)" stroke="var(--svg-accent)" strokeWidth="2" />
        <path d="M31 31l5 5" stroke="var(--amber)" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
      <circle cx="14" cy="22" r="7" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <circle cx="30" cy="22" r="7" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <path d="M17.5 22h9" stroke="var(--amber)" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M24 18.5l3.5 3.5L24 25.5" stroke="var(--svg-accent)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function CategoryArtwork({ category = "", compact = false }) {
  const patternId = useId();
  const key = String(category).toLowerCase();
  let glyph = (
    <>
      <rect x="20" y="14" width="40" height="32" rx="6" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" />
      <rect x="27" y="21" width="16" height="10" rx="2" fill="var(--svg-accent)" />
      <circle cx="51" cy="26" r="3" fill="var(--amber)" />
      <path d="M27 38h26" stroke="var(--line)" strokeWidth="2" strokeLinecap="round" />
    </>
  );

  if (key.includes("spectro")) {
    glyph = (
      <>
        <polygon points="40,12 58,44 22,44" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" strokeLinejoin="round" />
        <path d="M12 28h19" stroke="var(--svg-accent)" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M48 25l18-5M49 30l18 0M48 35l18 5" stroke="var(--amber)" strokeWidth="2" strokeLinecap="round" />
      </>
    );
  } else if (key.includes("micro")) {
    glyph = (
      <>
        <path d="M35 12h10v14l-5 5-5-5V12Z" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" strokeLinejoin="round" />
        <path d="M44 19c7 2 10 8 10 15s-5 12-14 12H24" fill="none" stroke="var(--svg-accent)" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M26 37h18" stroke="var(--amber)" strokeWidth="2.2" strokeLinecap="round" />
      </>
    );
  } else if (key.includes("diffract")) {
    glyph = (
      <>
        <circle cx="40" cy="30" r="16" fill="none" stroke="var(--line)" strokeWidth="1.5" strokeDasharray="3 3" />
        <circle cx="40" cy="30" r="9" fill="none" stroke="var(--ink)" strokeWidth="2" />
        <circle cx="40" cy="30" r="3.2" fill="var(--amber)" />
        <path d="M16 30h48M40 10v40" stroke="var(--svg-accent)" strokeWidth="1.4" opacity="0.55" />
      </>
    );
  } else if (key.includes("vacuum") || key.includes("cryo")) {
    glyph = (
      <>
        <circle cx="40" cy="30" r="15" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" />
        <circle cx="40" cy="30" r="6" fill="var(--svg-accent)" />
        <path d="M40 15v9M53 38l-8-5M27 38l8-5" stroke="var(--amber)" strokeWidth="2.1" strokeLinecap="round" />
      </>
    );
  } else if (key.includes("precision")) {
    glyph = (
      <>
        <rect x="18" y="18" width="44" height="24" rx="5" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" />
        <path d="M24 34c4-9 8-9 12 0s8 9 12 0 4-6 8-6" fill="none" stroke="var(--svg-accent)" strokeWidth="2.1" strokeLinecap="round" />
        <circle cx="56" cy="24" r="2.6" fill="var(--amber)" />
      </>
    );
  }

  return (
    <div className={compact ? "ee-art ee-art-compact" : "ee-art"} aria-hidden="true">
      <svg viewBox="0 0 80 60" width="80" height="60" fill="none">
        <defs>
          <pattern id={patternId} width="10" height="10" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r="0.9" fill="var(--line)" opacity="0.32" />
          </pattern>
        </defs>
        <rect width="80" height="60" fill={`url(#${patternId})`} />
        {glyph}
      </svg>
      {category && <span className="ee-art-tag">{category}</span>}
    </div>
  );
}

export function IconChevronLeft({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M12.5 5l-5 5 5 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconChevronRight({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M7.5 5l5 5-5 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconArrowLeft({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M15 10H5m0 0l4-4m-4 4l4 4" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconArrowRight({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M5 10h10m0 0l-4-4m4 4l-4 4" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconMenu({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M3.5 5.5h13M3.5 10h13M3.5 14.5h13" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

export function IconClose({ size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M5 5l10 10M15 5l-10 10" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

export function IconSearch({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="9" cy="9" r="5.5" stroke="currentColor" strokeWidth="1.9" />
      <path d="M13.2 13.2l3.8 3.8" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

export function IconDirectory({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <rect x="3" y="3" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.8" />
      <rect x="11" y="3" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.8" />
      <rect x="3" y="11" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.8" />
      <rect x="11" y="11" width="6" height="6" rx="1.5" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

export function IconBuy({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M12.5 3.5a4 4 0 0 0-4.9 5.4L3.5 13a1.5 1.5 0 0 0 2.1 2.1l4.1-4.1a4 4 0 0 0 5.4-4.9l-2.3 2.3-2.1-2.1 2.3-2.3Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
    </svg>
  );
}

export function IconSell({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="10" cy="10" r="6.8" stroke="currentColor" strokeWidth="1.8" />
      <path d="M10 6.8v6.4M6.8 10h6.4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function IconUser({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="10" cy="6.8" r="3" stroke="currentColor" strokeWidth="1.8" />
      <path d="M4.2 16.2c.9-2.8 3.2-4.2 5.8-4.2s4.9 1.4 5.8 4.2" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function IconShield({ size = 16 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M10 2.5l6 2.5v4.8c0 3.9-2.6 6.8-6 7.7-3.4-.9-6-3.8-6-7.7V5l6-2.5Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <path d="M7.5 10l1.8 1.8 3.4-3.6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconEmpty({ size = 36 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <polygon points="20,4 34,12 34,28 20,36 6,28 6,12" fill="var(--svg-tile)" stroke="var(--line)" strokeWidth="1.8" />
      <path d="M14 20h12M20 14v12" stroke="var(--soft)" strokeWidth="1.8" strokeLinecap="round" opacity="0.75" />
    </svg>
  );
}

export function IconHub({ kind }) {
  if (kind === "equipment") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <rect x="3" y="4" width="14" height="12" rx="2.5" stroke="currentColor" strokeWidth="1.8" />
        <rect x="6" y="7" width="6" height="4" rx="1" fill="currentColor" />
        <circle cx="14" cy="9" r="1.2" fill="var(--amber)" />
      </svg>
    );
  }
  if (kind === "people") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <circle cx="7.5" cy="7" r="2.5" stroke="currentColor" strokeWidth="1.8" />
        <circle cx="13.5" cy="8" r="2" stroke="currentColor" strokeWidth="1.6" />
        <path d="M2.8 16c.8-2.4 2.6-3.5 4.7-3.5s3.9 1.1 4.7 3.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M12.5 12.8c1.7.2 3.1 1.1 3.7 3.2" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    );
  }
  if (kind === "requests") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M4 5h12v10H4V5Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
        <path d="M8 10h5m-2-2l2 2-2 2" stroke="var(--amber)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (kind === "approvals") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <circle cx="10" cy="10" r="7" stroke="currentColor" strokeWidth="1.8" />
        <path d="M7 10.2l2 2 4-4.2" stroke="var(--amber)" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (kind === "figures") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M4 15V9" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M10 15V5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M16 15v-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M3 16.5h14" stroke="var(--amber)" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M5 8a5 5 0 1 1 10 0c0 3.2 1.3 4.5 1.3 4.5H3.7S5 11.2 5 8Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <path d="M8.3 15.2a1.8 1.8 0 0 0 3.4 0" stroke="var(--amber)" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}
