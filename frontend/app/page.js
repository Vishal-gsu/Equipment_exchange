"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { IconChevronRight, PathIllustration, ProblemIllustration } from "../components/BrandSvg";
import { GateFooter, GateFrame, GateHeader } from "../components/GateChrome";
import { api, asset } from "../lib/api";

const reasons = [
  ["01", "Saves public money.", "Instead of buying a new instrument, or paying a long import bill, an institute can source a working component from a peer institution at a fraction of the cost."],
  ["02", "Cuts months of delay.", "Researchers and students stop losing whole semesters waiting for overseas spares and customs clearance."],
  ["03", "Turns scrap into value.", "A decommissioned machine is no longer written off as dead equipment. The institute recovers value from surplus hardware and helps another lab stay operational."],
  ["04", "Keeps the record clear.", "This is an institution-to-institution exchange, with audit-ready records, verified specifications, and a clear handover of ownership."],
];

const path = [
  ["01", "List what is available.", "When a lab retires a machine, or has a partly damaged system, it lists the still-working parts, with photographs and model numbers."],
  ["02", "Post what is missing.", "A lab with a stalled instrument posts the exact part it needs to bring that machine back to life."],
  ["03", "Match the part.", "RePair matches available parts with open requests across institutes. A match is a candidate. It does not certify fit or safety."],
  ["04", "Confirm the transfer.", "Once both sides confirm compatibility and terms, the transfer is logged. The buying lab gets a working machine, and the selling lab has a documented recovery of the asset."],
];

export default function LandingPage() {
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    api("/api/me").then((data) => setSignedIn(Boolean(data.actor))).catch(() => setSignedIn(false));
  }, []);

  const href = signedIn ? "/home" : "/login";
  const label = signedIn ? "Continue" : "Sign in";

  return (
    <div className="gate gate-landing">
      <GateFrame header={<GateHeader actionHref={href} actionLabel={label} />}>
        <main>
          <div className="gate-stage">
            <section className="gate-raised gate-hero gate-hero-brand">
              <img
                src={asset("/repair-logo.png")}
                width="652"
                height="662"
                alt="RePair. The national equipment matchmaking exchange. Repairing India's science by re-pairing its parts."
              />
              <p className="gate-lead">
                A single broken part can silence a microscope, a spectrometer, a vacuum pump, or a laser.
                Another institute may already hold that working part.
              </p>
              <div className="gate-hero-actions">
                <Link className="gate-solid" href={href}>
                  <span>{label}</span>
                  <IconChevronRight size={16} />
                </Link>
                {!signedIn && (
                  <Link className="gate-line" href="/register">Register</Link>
                )}
              </div>
            </section>
          </div>

          <section className="gate-block" id="idea">
            <h2>The idea, in plain English</h2>
            <div className="gate-prose">
              <p>
                Every year, scientific instruments worth crores of rupees go silent in universities and research labs
                because one part has failed. The original maker may have stopped supplying that part, or an imported
                replacement can take months to clear. Meanwhile, another institute may have a retired or partly damaged
                machine with that exact working part sitting unused.
              </p>
              <p>
                RePair is a matchmaking platform for that gap. It finds healthy, usable parts from retired or damaged
                lab machines and pairs them with the institute that needs them to get a critical machine running again.
              </p>
            </div>
          </section>

          <section className="gate-block" id="why">
            <h2>Why this matters</h2>
            <p className="gate-lead">India has already built the instruments. The next step is keeping them alive.</p>
            <div className="gate-cards gate-cards-four">
              {reasons.map(([number, title, text], idx) => (
                <article className="gate-card" key={number}>
                  <div className="gate-card-head">
                    <p className="gate-kicker">{number}</p>
                    <ProblemIllustration index={idx % 3} />
                  </div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </article>
              ))}
            </div>
          </section>

          <section className="gate-block" id="path">
            <h2>How RePair works</h2>
            <p className="gate-lead">Four steps, from a stored part to a machine that runs again.</p>
            <div className="gate-cards gate-cards-four">
              {path.map(([number, title, text], idx) => (
                <article className="gate-card" key={title}>
                  <div className="gate-card-head">
                    <p className="gate-kicker">{number}</p>
                    <PathIllustration index={idx % 3} />
                  </div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </article>
              ))}
            </div>
          </section>

          <section className="gate-block" id="picture">
            <h2>The bigger picture</h2>
            <div className="gate-prose">
              <p>
                India has invested heavily in research infrastructure. The next leap is not only buying more machines.
                It is making sure the machines already owned stay alive, productive, and connected.
              </p>
              <p>
                RePair turns isolated storerooms into a shared safety net: one lab&apos;s retired machine becomes
                another lab&apos;s working instrument.
              </p>
            </div>
          </section>
        </main>
        <GateFooter />
      </GateFrame>
    </div>
  );
}
