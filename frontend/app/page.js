"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { BrandLogo, IconChevronRight, IconClose, IconMenu } from "../components/BrandSvg";
import ThemeToggle from "../components/ThemeToggle";
import { api } from "../lib/api";
import { FOOTER_DISCLOSURE, FOOTER_OPERATOR, POLICY_LINKS } from "../lib/legalCopy";

const STEPS = [
  ["1", "List the instrument", "Add make, model, photos, and parts. Serial numbers and PDFs stay private."],
  ["2", "Surface candidate matches", "Compared by equipment type first, then exact component details."],
  ["3", "Connect directly", "Send a request. Contact details unlock only after the owner accepts."],
];

function EditorialCorner({ pos }) {
  return (
    <svg className={`lp-corner lp-corner-${pos}`} viewBox="0 0 52 52" fill="none" aria-hidden="true">
      <path d="M12 52V28L28 12H52" stroke="var(--lp-hud-line)" strokeWidth="1" />
      <path d="M6.5 26V19.5L19.5 6.5H26" stroke="var(--lp-hud-accent)" strokeWidth="2.2" strokeLinecap="square" />
      <circle cx="8" cy="8" r="1.3" fill="var(--lp-teal)" />
    </svg>
  );
}

export default function LandingPage() {
  const scrollRef = useRef(null);
  const [signedIn, setSignedIn] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    api("/api/me").then((data) => setSignedIn(Boolean(data.actor))).catch(() => setSignedIn(false));
  }, []);

  useEffect(() => {
    const mq = window.matchMedia("(min-width: 861px)");
    const close = () => {
      if (mq.matches) setMenuOpen(false);
    };
    mq.addEventListener("change", close);
    return () => mq.removeEventListener("change", close);
  }, []);

  useEffect(() => {
    const scroller = scrollRef.current;
    if (!scroller) return undefined;

    function updateProgress() {
      const max = scroller.scrollHeight - scroller.clientHeight;
      setProgress(max > 0 ? Math.min(1, scroller.scrollTop / max) : 0);
    }

    scroller.addEventListener("scroll", updateProgress, { passive: true });
    window.addEventListener("resize", updateProgress);
    updateProgress();

    const targets = Array.from(scroller.querySelectorAll(".lp-reveal, .lp-clip-img, .lp-clip-text"));

    function revealVisible() {
      const box = scroller.getBoundingClientRect();
      const triggerY = box.bottom - 24;
      for (const el of targets) {
        if (el.classList.contains("is-in")) continue;
        const rect = el.getBoundingClientRect();
        if (rect.top <= triggerY) {
          el.classList.add("is-in");
        }
      }
    }

    function onScroll() {
      updateProgress();
      revealVisible();
    }

    scroller.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    updateProgress();
    revealVisible();

    let observer;
    if ("IntersectionObserver" in window) {
      observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting || entry.boundingClientRect.top < scroller.getBoundingClientRect().bottom) {
              entry.target.classList.add("is-in");
              observer.unobserve(entry.target);
            }
          });
        },
        { root: scroller, rootMargin: "0px 0px 40px 0px", threshold: 0 },
      );
      targets.forEach((el) => {
        if (!el.classList.contains("is-in")) observer.observe(el);
      });
    } else {
      targets.forEach((el) => el.classList.add("is-in"));
    }

    // Safety pass after fonts/images settle so nothing remains clipped on initial paint or HMR
    const timer = window.setTimeout(revealVisible, 250);

    return () => {
      window.clearTimeout(timer);
      if (observer) observer.disconnect();
      scroller.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  function jumpTo(event, id) {
    event.preventDefault();
    setMenuOpen(false);
    const scroller = scrollRef.current;
    const target = document.getElementById(id);
    if (!scroller || !target) return;
    const top = target.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop;
    scroller.scrollTo({ top: Math.max(0, top - 8), behavior: "smooth" });
  }

  const href = signedIn ? "/home" : "/login";
  const ctaLabel = signedIn ? "Open Exchange" : "Sign in";

  return (
    <div className="lp">
      {/* Opaque editorial corner-to-corner border frame */}
      <div className="lp-hud" aria-hidden="true">
        <div className="lp-mask lp-mask-t" />
        <div className="lp-mask lp-mask-b" />
        <div className="lp-mask lp-mask-l" />
        <div className="lp-mask lp-mask-r" />
        <div className="lp-cmask lp-cmask-tl" />
        <div className="lp-cmask lp-cmask-tr" />
        <div className="lp-cmask lp-cmask-bl" />
        <div className="lp-cmask lp-cmask-br" />
        <div className="lp-edge lp-edge-t" />
        <div className="lp-edge lp-edge-b" />
        <div className="lp-edge lp-edge-l" />
        <div className="lp-edge lp-edge-r" />
        <div className="lp-progress" style={{ transform: `scaleX(${progress.toFixed(4)})` }} />
        <EditorialCorner pos="tl" />
        <EditorialCorner pos="tr" />
        <EditorialCorner pos="bl" />
        <EditorialCorner pos="br" />
        <div className="lp-ticks lp-ticks-t">
          <i /><i /><i className="is-accent" /><i /><i />
        </div>
        <div className="lp-ticks lp-ticks-b">
          <i /><i /><i className="is-accent" /><i /><i />
        </div>
      </div>

      <div className="lp-inner">
        {/* Opaque floating header dock */}
        <div className="lp-header-dock">
          <div className="lp-header-wrap">
            <header className="lp-header">
              <a className="lp-brand" href="#top" onClick={(e) => jumpTo(e, "top")} aria-label="RePair — Home">
                <BrandLogo compact />
              </a>

              <nav className="lp-nav" aria-label="Primary">
                <a href="#story" onClick={(e) => jumpTo(e, "story")}>The Story</a>
                <a href="#how" onClick={(e) => jumpTo(e, "how")}>How It Works</a>
                <a href="#example" onClick={(e) => jumpTo(e, "example")}>Example</a>
                <a href="#network" onClick={(e) => jumpTo(e, "network")}>Network</a>
              </nav>

              <div className="lp-header-end">
                <ThemeToggle />
                <Link className="lp-btn lp-btn-ghost lp-btn-sm lp-setup-desktop" href="/setup">Set up</Link>
                <Link className="lp-btn lp-btn-primary lp-btn-sm lp-header-cta-desktop" href={href}>
                  <span>{ctaLabel}</span>
                  <IconChevronRight size={14} />
                </Link>
                <button
                  type="button"
                  className="lp-menu-btn"
                  aria-expanded={menuOpen}
                  aria-label={menuOpen ? "Close menu" : "Open menu"}
                  onClick={() => setMenuOpen((open) => !open)}
                >
                  {menuOpen ? <IconClose size={17} /> : <IconMenu size={17} />}
                </button>
              </div>
            </header>

            {menuOpen && (
              <nav className="lp-drawer" aria-label="Mobile navigation">
                <a href="#story" onClick={(e) => jumpTo(e, "story")}>The Story</a>
                <a href="#how" onClick={(e) => jumpTo(e, "how")}>How It Works</a>
                <a href="#example" onClick={(e) => jumpTo(e, "example")}>Example</a>
                <a href="#network" onClick={(e) => jumpTo(e, "network")}>Network</a>
                <Link href="/setup" onClick={() => setMenuOpen(false)}>Set up an institute</Link>
                <Link href={href} onClick={() => setMenuOpen(false)}>{ctaLabel}</Link>
              </nav>
            )}
          </div>
        </div>

        <div className="lp-scroll" ref={scrollRef}>
          <main id="top">
            {/* Chapter 1 — Hero */}
            <section className="lp-hero" aria-labelledby="hero-title">
              <div className="lp-container lp-hero-grid">
                <div className="lp-reveal is-in">
                  <p className="lp-eyebrow">Scientific Spares Exchange</p>
                  <h1 className="lp-h1 lp-hero-text-clip" id="hero-title">
                    Repairing science by <em>re-pairing</em> its parts.
                  </h1>
                  <p className="lp-lede">
                    When one failed part pauses an instrument, another institute may already hold the matching module.
                  </p>
                  <div className="lp-actions">
                    <Link className="lp-btn lp-btn-primary" href={href}>
                      <span>{ctaLabel}</span>
                      <IconChevronRight size={16} />
                    </Link>
                    <a className="lp-btn lp-btn-ghost" href="#story" onClick={(e) => jumpTo(e, "story")}>
                      See the story
                    </a>
                  </div>
                  <p className="lp-note">
                    Matches are candidates only. Fit, safety, and any arrangement stay with the participating institutes.
                  </p>
                </div>

                <div className="lp-hero-media">
                  <figure className="lp-frame-img lp-ratio-square lp-hero-clip">
                    <img
                      src="/images/hero-repair.jpg"
                      width="1024"
                      height="1024"
                      alt="A benchtop X-ray diffractometer with an open side bay paired beside its matching replacement module"
                    />
                  </figure>
                  <div className="lp-float-chip lp-chip-tl">
                    <span className="lp-pill lp-pill-copper">Needed</span>
                    <strong>XRD · Pump module</strong>
                  </div>
                  <div className="lp-float-chip lp-chip-br">
                    <span className="lp-pill lp-pill-teal">Candidate match</span>
                    <strong>Same model listed</strong>
                  </div>
                </div>
              </div>
            </section>

            {/* Chapter 2 — The Story */}
            <section className="lp-section lp-band" id="story" aria-labelledby="story-title">
              <div className="lp-container lp-two-col">
                <figure className="lp-frame-img lp-ratio-4-3 lp-clip-img">
                  <img
                    src="/images/lab-repaired.jpg"
                    width="1200"
                    height="900"
                    alt="Side-by-side laboratories showing a failed copper-marked module in one spectrometer matched with a reusable teal module from a retired twin instrument"
                  />
                </figure>
                <div className="lp-reveal">
                  <p className="lp-eyebrow">The story</p>
                  <h2 className="lp-h2 lp-clip-text" id="story-title">One failed part. A whole lab paused.</h2>
                  <p className="lp-lede">
                    Replacements take months or vanish from catalogs. Across another campus, a retired twin holds the working assembly.
                  </p>
                  <div className="lp-metrics">
                    <div className="lp-metric">
                      <strong>Private</strong>
                      <span>Serials &amp; PDFs stay local</span>
                    </div>
                    <div className="lp-metric">
                      <strong>Exact</strong>
                      <span>Matched by type &amp; model</span>
                    </div>
                    <div className="lp-metric">
                      <strong>Direct</strong>
                      <span>Owner-approved contact</span>
                    </div>
                  </div>
                </div>
              </div>
            </section>

            {/* Chapter 3 — How It Works */}
            <section className="lp-section" id="how" aria-labelledby="how-title">
              <div className="lp-container lp-how-grid">
                <div className="lp-reveal">
                  <p className="lp-eyebrow">How it works</p>
                  <h2 className="lp-h2 lp-clip-text" id="how-title">Three steps. Full control.</h2>
                  <ol className="lp-steps">
                    {STEPS.map(([num, title, desc]) => (
                      <li className="lp-step" key={num}>
                        <span className="lp-step-num" aria-hidden="true">{num}</span>
                        <div>
                          <h3>{title}</h3>
                          <p>{desc}</p>
                        </div>
                      </li>
                    ))}
                  </ol>
                </div>

                <figure className="lp-frame-img lp-ratio-3-4 lp-clip-img">
                  <img
                    src="/images/workshop-parts.jpg"
                    width="900"
                    height="1200"
                    alt="Overhead flat-lay of scientific instrument repair components including a vacuum flange, brass fitting, glass prism, circuit board, microscope objective, ceramic sensor, hex driver, and braided copper tubing"
                  />
                </figure>
              </div>
            </section>

            {/* Chapter 4 — Real Example */}
            <section className="lp-section lp-band" id="example" aria-labelledby="example-title">
              <div className="lp-container">
                <div className="lp-reveal">
                  <p className="lp-eyebrow">In practice</p>
                  <h2 className="lp-h2 lp-clip-text" id="example-title">An XRD needs a chiller.</h2>
                </div>
                <div className="lp-wide-wrap">
                  <figure className="lp-frame-img lp-ratio-16-9 lp-example-frame lp-clip-img">
                    <img
                      src="/images/xrd-chiller-example.jpg"
                      width="1408"
                      height="768"
                      alt="A sunlit university laboratory showing an X-ray diffractometer connected to its matching recirculating chiller, with an NMR magnet and electron microscope blurred in the background"
                    />
                  </figure>
                  <div className="lp-overlay lp-reveal">
                    <span className="lp-pill lp-pill-teal">Category precision</span>
                    <h3>Same instrument family first.</h3>
                    <p>
                      A chiller listed under XRD surfaces as a match — never confused with an unrelated NMR or electron microscope.
                    </p>
                  </div>
                </div>
              </div>
            </section>

            {/* Chapter 5 — Both Sides & Network Panorama */}
            <section className="lp-section" id="network" aria-labelledby="network-title">
              <div className="lp-container">
                <div className="lp-roles lp-reveal">
                  <div className="lp-role">
                    <span className="lp-pill lp-pill-copper">Supply</span>
                    <h3>Have a spare?</h3>
                    <p>List reusable parts under their parent instrument.</p>
                  </div>
                  <div className="lp-role-bridge">Same institute account</div>
                  <div className="lp-role">
                    <span className="lp-pill lp-pill-teal">Demand</span>
                    <h3>Need a spare?</h3>
                    <p>Post the part you need and watch for matching listings.</p>
                  </div>
                </div>

                <div className="lp-network-card lp-clip-img" id="network-title">
                  <img
                    src="/images/network-india.jpg"
                    width="1408"
                    height="768"
                    alt="Minimalist map of India showing connected research institutes linked by teal and copper exchange arcs"
                  />
                  <div className="lp-network-copy">
                    <p className="lp-eyebrow">The bigger picture</p>
                    <h2 className="lp-clip-text">Make the most of what already exists.</h2>
                    <p>Stronger labs begin by keeping great instruments in use.</p>
                  </div>
                </div>

                <div className="lp-cta lp-reveal">
                  <h2 className="lp-h2 lp-clip-text">Bring your next stopped instrument back into use.</h2>
                  <div className="lp-actions">
                    <Link className="lp-btn lp-btn-primary" href={href}>
                      <span>{ctaLabel}</span>
                      <IconChevronRight size={16} />
                    </Link>
                    <Link className="lp-btn lp-btn-ghost" href="/setup">Set up an institute</Link>
                  </div>
                </div>
              </div>
            </section>
          </main>

          <footer className="lp-footer">
            <div className="lp-container">
              <p className="lp-footer-disclosure">{FOOTER_DISCLOSURE}</p>
              <div className="lp-footer-grid">
                <div>
                  <a className="lp-footer-brand" href="#top" onClick={(e) => jumpTo(e, "top")} aria-label="RePair — Back to top">
                    <BrandLogo variant="light" compact />
                  </a>
                  <p className="lp-footer-tag">Repairing India&apos;s science by re-pairing its parts.</p>
                  <p className="lp-footer-tag">{FOOTER_OPERATOR}</p>
                </div>
                <div>
                  <h3>Explore</h3>
                  <ul>
                    <li><a href="#story" onClick={(e) => jumpTo(e, "story")}>The Story</a></li>
                    <li><a href="#how" onClick={(e) => jumpTo(e, "how")}>How It Works</a></li>
                    <li><a href="#example" onClick={(e) => jumpTo(e, "example")}>Example</a></li>
                    <li><a href="#network" onClick={(e) => jumpTo(e, "network")}>Network</a></li>
                    <li><Link href="/faq">FAQs</Link></li>
                  </ul>
                </div>
                <div>
                  <h3>Access</h3>
                  <ul>
                    <li><Link href="/login">Sign in</Link></li>
                    <li><Link href="/setup">Set up an institute</Link></li>
                  </ul>
                </div>
                <div>
                  <h3>Policies</h3>
                  <ul>
                    {POLICY_LINKS.filter(([href]) => href !== "/faq").map(([href, label]) => (
                      <li key={href}><Link href={href}>{label}</Link></li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </footer>
        </div>
      </div>
    </div>
  );
}
