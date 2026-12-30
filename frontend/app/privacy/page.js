"use client";

import PublicDoc from "../../components/PublicDoc";
import { PRIVACY_SECTIONS } from "../../lib/privacyCopy";

export default function PrivacyPage() {
  return (
    <PublicDoc
      kicker="Policy"
      title="Privacy Notice"
      lead="This draft notice describes how I-STEM Repair, branded RePair on this site, processes account, listing, and contact-request information."
      draft="Draft. This Privacy Notice is not final. It stays unpublished as a finished policy until the operator name, grievance contact, and legal review are filled in."
    >
      {PRIVACY_SECTIONS.map((section) => (
        <section key={section.title}>
          <h2>{section.title}</h2>
          {section.paragraphs.map((paragraph) => (
            <p key={paragraph}>{paragraph}</p>
          ))}
        </section>
      ))}
    </PublicDoc>
  );
}
