"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  BrandLogo,
  IconArrowLeft,
  IconBuy,
  IconClose,
  IconDirectory,
  IconMenu,
  IconSell,
  IconUser,
} from "./BrandSvg";
import { GateFooter, GateFrame } from "./GateChrome";
import ThemeToggle from "./ThemeToggle";
import { api, setActorId } from "../lib/api";

function Bell({ count, onClick }) {
  const label = count ? `${count} notices` : "Notices";
  return (
    <Link className="gate-bell" href="/notifications" aria-label={label} onClick={onClick}>
      <svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true">
        <path
          d="M6 9a6 6 0 1 1 12 0c0 4 1.5 5.5 1.5 5.5H4.5S6 13 6 9Z"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.9"
          strokeLinejoin="round"
        />
        <path d="M10 18.5a2 2 0 0 0 4 0" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
      </svg>
      {count > 0 && <span className="gate-bell-count">{count > 9 ? "9+" : count}</span>}
    </Link>
  );
}

export default function Shell({ children }) {
  const path = usePathname();
  const router = useRouter();
  const [auth, setAuth] = useState(null);
  const [actor, setActor] = useState(null);
  const [notices, setNotices] = useState(0);
  const [menuOpen, setMenuOpen] = useState(false);

  async function load() {
    try {
      const me = await api("/api/me");
      setAuth(me.auth);
      setActor(me.actor || null);
      if (me.auth === "session" && me.actor?.roles?.length) {
        const data = await api("/api/notifications").catch(() => null);
        setNotices(data && data.unread ? data.unread : 0);
      } else {
        setNotices(0);
      }
    } catch {
      setAuth(null);
      setActor(null);
      setNotices(0);
    }
  }

  useEffect(() => {
    load();
    const onChange = () => load();
    window.addEventListener("equip-actor", onChange);
    return () => window.removeEventListener("equip-actor", onChange);
  }, []);

  useEffect(() => {
    setMenuOpen(false);
    load();
  }, [path]);

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 901px)");
    const close = () => {
      if (mq.matches) setMenuOpen(false);
    };
    mq.addEventListener("change", close);
    return () => mq.removeEventListener("change", close);
  }, []);

  async function signOut() {
    setMenuOpen(false);
    await api("/api/auth/logout", { method: "POST" }).catch(() => {});
    setActorId("");
    router.push("/");
  }

  function back() {
    setMenuOpen(false);
    if (typeof window !== "undefined" && window.history.length > 1) router.back();
    else router.push(path === "/home" ? "/" : "/home");
  }

  if (
    path === "/"
    || path === "/login"
    || path === "/register"
    || path === "/setup"
    || path === "/faq"
    || path === "/terms"
    || path === "/privacy"
    || path === "/guidelines"
    || path === "/report"
  ) return children;

  const signedIn = auth === "session";
  const canSell = Boolean(actor?.roles?.length);
  const isActive = (prefix) => (path === prefix || path.startsWith(`${prefix}/`) ? " is-active" : "");

  const headerBar = (
    <div className="gate-header-wrap">
      <header className="gate-header gate-header-app">
        <div className="gate-header-start">
          <button className="gate-line gate-back-btn" type="button" onClick={back} aria-label="Go back">
            <IconArrowLeft size={15} />
            <span className="gate-back-label">Back</span>
          </button>
          <Link className="gate-mark" href={signedIn ? "/home" : "/"}>
            <BrandLogo compact />
          </Link>
        </div>

        {signedIn ? (
          <>
            <nav className="gate-nav gate-nav-desktop" aria-label="Exchange">
              <Link className={`gate-line${isActive("/home") || isActive("/directory") ? " is-active" : ""}`} href="/home">
                <IconDirectory size={15} />
                <span>Home</span>
              </Link>
              <Link className={`gate-solid${isActive("/buy")}`} href="/buy">
                <IconBuy size={15} />
                <span>Buy a spare</span>
              </Link>
              {canSell && (
              <Link className={`gate-solid${isActive("/sell")}`} href="/sell">
                <IconSell size={15} />
                <span>Sell a spare</span>
              </Link>
              )}
              <Link className={`gate-line${isActive("/match")}`} href="/match">
                <span>Match</span>
              </Link>
            </nav>

            <nav className="gate-header-end" aria-label="Account">
              <ThemeToggle />
              <Bell count={notices} onClick={() => setMenuOpen(false)} />
              <Link className={`gate-line gate-profile-desktop${isActive("/profile")}`} href="/profile">
                <IconUser size={15} />
                <span>Profile</span>
              </Link>
              <button className="gate-link gate-signout-desktop" type="button" onClick={signOut}>
                Sign out
              </button>
              <button
                type="button"
                className="gate-line gate-menu-btn"
                aria-expanded={menuOpen}
                aria-label={menuOpen ? "Close menu" : "Open workspace menu"}
                onClick={() => setMenuOpen((open) => !open)}
              >
                {menuOpen ? <IconClose size={17} /> : <IconMenu size={17} />}
              </button>
            </nav>
          </>
        ) : (
          <div className="gate-header-end">
            <ThemeToggle />
            <Link className="gate-solid" href="/login">Sign in</Link>
          </div>
        )}
      </header>

      {signedIn && menuOpen && (
        <nav className="gate-mobile-drawer" aria-label="Mobile workspace navigation">
          <Link href="/home" onClick={() => setMenuOpen(false)}>
            <IconDirectory size={15} />
            <span>Home &amp; Carousels</span>
          </Link>
          <Link href="/directory" onClick={() => setMenuOpen(false)}>
            <IconDirectory size={15} />
            <span>Listed Directory</span>
          </Link>
          <Link href="/asked-for" onClick={() => setMenuOpen(false)}>
            <IconBuy size={15} />
            <span>Asked For List</span>
          </Link>
          <Link href="/buy" onClick={() => setMenuOpen(false)}>
            <IconBuy size={15} />
            <span>Buy a spare</span>
          </Link>
          {canSell && (
          <Link href="/sell" onClick={() => setMenuOpen(false)}>
            <IconSell size={15} />
            <span>Sell a spare</span>
          </Link>
          )}
          <Link href="/match" onClick={() => setMenuOpen(false)}>
            <IconDirectory size={15} />
            <span>Match a spare</span>
          </Link>
          <Link href="/catalog" onClick={() => setMenuOpen(false)}>
            <IconDirectory size={15} />
            <span>Catalog</span>
          </Link>
          <Link href="/profile" onClick={() => setMenuOpen(false)}>
            <IconUser size={15} />
            <span>Profile</span>
          </Link>
          <button type="button" className="gate-drawer-signout" onClick={signOut}>
            Sign out
          </button>
        </nav>
      )}
    </div>
  );

  return (
    <div className="gate">
      <GateFrame header={headerBar}>
        <main className="gate-stage">{children}</main>
        <GateFooter />
      </GateFrame>
    </div>
  );
}
