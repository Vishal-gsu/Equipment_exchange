"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { BrandLogo, IconChevronRight, IconClose, IconMenu } from "./BrandSvg";
import ThemeToggle from "./ThemeToggle";
import { FOOTER_DISCLOSURE, FOOTER_OPERATOR, POLICY_LINKS } from "../lib/legalCopy";

function revealHash() {
  const id = window.location.hash.slice(1);
  if (!id) return true;
  const scroller = document.querySelector(".gate-scroll");
  const target = document.getElementById(id);
  if (!scroller || !target) return false;
  const top = target.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop;
  scroller.scrollTo({ top: Math.max(0, top - 14), behavior: "smooth" });
  return true;
}

function CornerBracket({ pos }) {
  return (
    <svg
      className={`gate-hud-corner gate-hud-corner-${pos}`}
      viewBox="0 0 60 60"
      fill="none"
      aria-hidden="true"
    >
      {/* Inner chamfered perimeter stroke + subtle bevel */}
      <path
        d="M14 60V34L34 14H60"
        stroke="var(--hud-line)"
        strokeWidth="1.35"
        strokeLinejoin="miter"
      />
      <path
        d="M15.4 60V34.6L34.6 15.4H60"
        stroke="var(--hud-bevel)"
        strokeWidth="1"
        strokeLinejoin="miter"
      />
      {/* Primary copper corner bracket */}
      <path
        d="M7.5 31.5V23.5L23.5 7.5H31.5"
        stroke="var(--amber)"
        strokeWidth="3"
        strokeLinecap="square"
        strokeLinejoin="miter"
      />
      {/* Secondary outer precision ticks & chamfer tab */}
      <polygon points="34,2.8 46.5,2.8 43.5,6.3 31,6.3" fill="var(--amber)" />
      <path d="M51 4.5H58" stroke="var(--hud-line)" strokeWidth="1.3" strokeLinecap="round" />
      <path d="M4.5 36V44" stroke="var(--hud-line)" strokeWidth="1.3" strokeLinecap="round" />
      <circle cx="9.5" cy="9.5" r="1.4" fill="var(--ink)" />
    </svg>
  );
}

function TelemetryDots({ position }) {
  return (
    <div className={`gate-hud-telemetry gate-hud-telemetry-${position}`} aria-hidden="true">
      <span className="gate-hud-notch gate-hud-notch-l" />
      <div className="gate-hud-dots-row">
        {Array.from({ length: 9 }).map((_, idx) => (
          <i key={idx} className={idx >= 3 && idx <= 5 ? "is-core" : undefined} />
        ))}
      </div>
      <span className="gate-hud-notch gate-hud-notch-r" />
    </div>
  );
}

export function GateFrame({ header = null, children }) {
  useEffect(() => {
    let timer = 0;
    let last = null;
    const scroller = document.querySelector(".gate-scroll");
    const observer = new ResizeObserver(schedule);
    if (scroller) observer.observe(scroller);
    function schedule() {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        const id = window.location.hash.slice(1);
        const target = id && document.getElementById(id);
        if (!target) return;
        const y = target.getBoundingClientRect().top;
        revealHash();
        if (last !== null && Math.abs(y - last) < 2) observer.disconnect();
        last = y;
      }, 80);
    }
    schedule();
    window.addEventListener("hashchange", schedule);
    const stop = window.setTimeout(() => observer.disconnect(), 3000);
    return () => {
      observer.disconnect();
      window.clearTimeout(timer);
      window.clearTimeout(stop);
      window.removeEventListener("hashchange", schedule);
    };
  }, []);

  return (
    <div className="gate-frame">
      {/* Subtle canvas hexagonal lattice decoration behind content */}
      <svg className="gate-hex-bg" viewBox="0 0 220 220" fill="none" aria-hidden="true">
        <polygon points="60,20 95,40 95,80 60,100 25,80 25,40" stroke="var(--line)" strokeWidth="1" />
        <polygon points="130,60 165,80 165,120 130,140 95,120 95,80" stroke="var(--line)" strokeWidth="1" />
        <polygon points="60,100 95,120 95,160 60,180 25,160 25,120" stroke="var(--line)" strokeWidth="1" />
        <circle cx="95" cy="80" r="2.5" fill="var(--line)" />
        <circle cx="95" cy="120" r="2.5" fill="var(--amber)" />
      </svg>

      {/* Opaque Sci-Tech HUD Bezel (masks scrolling content behind edges and corners) */}
      <div className="gate-hud" aria-hidden="true">
        <div className="gate-hud-mask gate-hud-mask-top" />
        <div className="gate-hud-mask gate-hud-mask-bottom" />
        <div className="gate-hud-mask gate-hud-mask-left" />
        <div className="gate-hud-mask gate-hud-mask-right" />
        <div className="gate-hud-corner-mask gate-hud-corner-mask-tl" />
        <div className="gate-hud-corner-mask gate-hud-corner-mask-tr" />
        <div className="gate-hud-corner-mask gate-hud-corner-mask-bl" />
        <div className="gate-hud-corner-mask gate-hud-corner-mask-br" />

        <div className="gate-hud-edge gate-hud-edge-top" />
        <div className="gate-hud-edge gate-hud-edge-bottom" />
        <div className="gate-hud-edge gate-hud-edge-left" />
        <div className="gate-hud-edge gate-hud-edge-right" />

        <CornerBracket pos="tl" />
        <CornerBracket pos="tr" />
        <CornerBracket pos="bl" />
        <CornerBracket pos="br" />

        <TelemetryDots position="top" />
        <TelemetryDots position="bottom" />

        <div className="gate-hud-matrix gate-hud-matrix-left">
          {Array.from({ length: 18 }).map((_, i) => <i key={i} />)}
        </div>
        <div className="gate-hud-capsule" />
        <div className="gate-hud-matrix gate-hud-matrix-right">
          {Array.from({ length: 18 }).map((_, i) => <i key={i} />)}
        </div>
      </div>

      {/* Inner structural layout: opaque floating header dock above scroll viewport */}
      <div className="gate-inner">
        {header && <div className="gate-header-dock">{header}</div>}
        <div className="gate-scroll">{children}</div>
      </div>
    </div>
  );
}

export function GateHeader({ actionHref, actionLabel }) {
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 721px)");
    const close = () => {
      if (mq.matches) setMenuOpen(false);
    };
    mq.addEventListener("change", close);
    return () => mq.removeEventListener("change", close);
  }, []);

  return (
    <div className="gate-header-wrap">
      <header className="gate-header">
        <Link className="gate-mark" href="/" onClick={() => setMenuOpen(false)}>
          <BrandLogo compact />
        </Link>
        <nav className="gate-nav gate-nav-desktop" aria-label="On this site">
          <Link href="/#story">The Story</Link>
          <Link href="/#how">How It Works</Link>
          <Link href="/#example">Example</Link>
          <Link href="/register">Register</Link>
        </nav>
        <div className="gate-header-end">
          <ThemeToggle />
          <Link className="gate-solid gate-header-cta" href={actionHref}>
            <span>{actionLabel}</span>
            <IconChevronRight size={15} />
          </Link>
          <button
            type="button"
            className="gate-line gate-menu-btn"
            aria-expanded={menuOpen}
            aria-label={menuOpen ? "Close menu" : "Open navigation menu"}
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? <IconClose size={17} /> : <IconMenu size={17} />}
          </button>
        </div>
      </header>
      {menuOpen && (
        <nav className="gate-mobile-drawer" aria-label="Mobile site navigation">
          <Link href="/#story" onClick={() => setMenuOpen(false)}>The Story</Link>
          <Link href="/#how" onClick={() => setMenuOpen(false)}>How It Works</Link>
          <Link href="/#example" onClick={() => setMenuOpen(false)}>Example</Link>
          <Link href="/#network" onClick={() => setMenuOpen(false)}>Network</Link>
          <Link href="/register" onClick={() => setMenuOpen(false)}>Register</Link>
        </nav>
      )}
    </div>
  );
}

export function GateFooter() {
  return (
    <footer className="gate-footer">
      <div className="gate-footer-inner">
        <div className="gate-footer-brand">
          <BrandLogo variant="light" compact />
          <p>Repairing India&apos;s science by re-pairing its parts.</p>
          <p>{FOOTER_OPERATOR}</p>
        </div>
        <nav className="gate-footer-col" aria-label="Explore">
          <p className="gate-footer-label">Explore</p>
          <Link href="/#story">The Story</Link>
          <Link href="/#how">How It Works</Link>
          <Link href="/#example">Example</Link>
          <Link href="/#network">Network</Link>
          <Link href="/faq">FAQs</Link>
          <Link href="/login">Sign in</Link>
          <Link href="/register">Register</Link>
        </nav>
        <nav className="gate-footer-col" aria-label="Policies">
          <p className="gate-footer-label">Policies</p>
          {POLICY_LINKS.filter(([href]) => href !== "/faq").map(([href, label]) => (
            <Link key={href} href={href}>{label}</Link>
          ))}
        </nav>
      </div>
      <p className="gate-footer-note">{FOOTER_DISCLOSURE}</p>
    </footer>
  );
}
