"use client";

import { GateFooter, GateFrame, GateHeader } from "./GateChrome";

export default function PublicDoc({ kicker, title, lead, draft = "", children }) {
  return (
    <div className="gate gate-login">
      <GateFrame header={<GateHeader actionHref="/login" actionLabel="Sign in" />}>
        <article className="gate-legal">
          <p className="gate-kicker">{kicker}</p>
          <h1 className="gate-title">{title}</h1>
          {lead && <p className="gate-lead gate-legal-lead">{lead}</p>}
          {draft && <p className="gate-draft" role="status">{draft}</p>}
          <div className="gate-legal-body">{children}</div>
        </article>
        <GateFooter />
      </GateFrame>
    </div>
  );
}
