"use client";

import { useId } from "react";
import { asset } from "../lib/api";

export function BrandLogo({ variant = "dark", compact = false }) {
  const light = variant === "light";
  const textColor = light ? "#FFFFFF" : "var(--ink)";
  const size = compact ? 28 : 34;

  return (
    <span className="ee-brand">
      <img
        className="ee-brand-mark"
        src={asset("/repair-mark.png")}
        width={size}
        height={size}
        alt=""
      />
      <span className="ee-brand-text" style={{ color: textColor }}>
        RePair
      </span>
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
        <circle cx="33" cy="13" r="6" fill="var(--svg-amber-bg)" stroke="#FE7917" strokeWidth="1.8" />
        <path d="M33 10.5v3M33 15.5h.01" stroke="#FE7917" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    );
  }
  if (index === 1) {
    return (
      <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <circle cx="21" cy="23" r="13" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
        <path d="M21 15v8l5.5 3.2" stroke="var(--svg-accent)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M16 7h10" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" />
        <path d="M32 10l4 3-4 3" stroke="#FE7917" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  return (
    <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
      <rect x="6" y="14" width="13" height="16" rx="3" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <rect x="25" y="14" width="13" height="16" rx="3" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <path d="M19 19c2.5-2.2 4.5-2.2 6 0" stroke="#FE7917" strokeWidth="2" strokeLinecap="round" />
      <path d="M25 25c-2.5 2.2-4.5 2.2-6 0" stroke="var(--svg-accent)" strokeWidth="2" strokeLinecap="round" />
      <circle cx="12.5" cy="22" r="2.2" fill="var(--svg-accent)" />
      <circle cx="31.5" cy="22" r="2.2" fill="#FE7917" />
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
        <circle cx="31" cy="26.5" r="2.7" stroke="#FE7917" strokeWidth="1.7" />
      </svg>
    );
  }
  if (index === 1) {
    return (
      <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <rect x="7" y="9" width="22" height="26" rx="4" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
        <path d="M12 16h12M12 21h7" stroke="var(--soft)" strokeWidth="1.8" strokeLinecap="round" />
        <circle cx="26" cy="26" r="7" fill="var(--svg-bg)" stroke="var(--svg-accent)" strokeWidth="2" />
        <path d="M31 31l5 5" stroke="#FE7917" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg className="ee-card-svg" width="44" height="44" viewBox="0 0 44 44" fill="none" aria-hidden="true">
      <circle cx="14" cy="22" r="7" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <circle cx="30" cy="22" r="7" fill="var(--svg-tile)" stroke="var(--ink)" strokeWidth="1.8" />
      <path d="M17.5 22h9" stroke="#FE7917" strokeWidth="2.2" strokeLinecap="round" />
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
      <circle cx="51" cy="26" r="3" fill="#FE7917" />
      <path d="M27 38h26" stroke="var(--line)" strokeWidth="2" strokeLinecap="round" />
    </>
  );

  if (key.includes("spectro")) {
    glyph = (
      <>
        <polygon points="40,12 58,44 22,44" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" strokeLinejoin="round" />
        <path d="M12 28h19" stroke="var(--svg-accent)" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M48 25l18-5M49 30l18 0M48 35l18 5" stroke="#FE7917" strokeWidth="2" strokeLinecap="round" />
      </>
    );
  } else if (key.includes("micro")) {
    glyph = (
      <>
        <path d="M35 12h10v14l-5 5-5-5V12Z" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" strokeLinejoin="round" />
        <path d="M44 19c7 2 10 8 10 15s-5 12-14 12H24" fill="none" stroke="var(--svg-accent)" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M26 37h18" stroke="#FE7917" strokeWidth="2.2" strokeLinecap="round" />
      </>
    );
  } else if (key.includes("diffract")) {
    glyph = (
      <>
        <circle cx="40" cy="30" r="16" fill="none" stroke="var(--line)" strokeWidth="1.5" strokeDasharray="3 3" />
        <circle cx="40" cy="30" r="9" fill="none" stroke="var(--ink)" strokeWidth="2" />
        <circle cx="40" cy="30" r="3.2" fill="#FE7917" />
        <path d="M16 30h48M40 10v40" stroke="var(--svg-accent)" strokeWidth="1.4" opacity="0.55" />
      </>
    );
  } else if (key.includes("vacuum") || key.includes("cryo")) {
    glyph = (
      <>
        <circle cx="40" cy="30" r="15" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" />
        <circle cx="40" cy="30" r="6" fill="var(--svg-accent)" />
        <path d="M40 15v9M53 38l-8-5M27 38l8-5" stroke="#FE7917" strokeWidth="2.1" strokeLinecap="round" />
      </>
    );
  } else if (key.includes("precision")) {
    glyph = (
      <>
        <rect x="18" y="18" width="44" height="24" rx="5" fill="var(--svg-bg)" stroke="var(--ink)" strokeWidth="2" />
        <path d="M24 34c4-9 8-9 12 0s8 9 12 0 4-6 8-6" fill="none" stroke="var(--svg-accent)" strokeWidth="2.1" strokeLinecap="round" />
        <circle cx="56" cy="24" r="2.6" fill="#FE7917" />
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
        <circle cx="14" cy="9" r="1.2" fill="#FE7917" />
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
        <path d="M8 10h5m-2-2l2 2-2 2" stroke="#FE7917" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (kind === "approvals") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <circle cx="10" cy="10" r="7" stroke="currentColor" strokeWidth="1.8" />
        <path d="M7 10.2l2 2 4-4.2" stroke="#FE7917" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (kind === "figures") {
    return (
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M4 15V9" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M10 15V5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M16 15v-4" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        <path d="M3 16.5h14" stroke="#FE7917" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M5 8a5 5 0 1 1 10 0c0 3.2 1.3 4.5 1.3 4.5H3.7S5 11.2 5 8Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <path d="M8.3 15.2a1.8 1.8 0 0 0 3.4 0" stroke="#FE7917" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}
