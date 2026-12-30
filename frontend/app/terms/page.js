"use client";

import PublicDoc from "../../components/PublicDoc";
import { TERMS_SECTIONS } from "../../lib/termsCopy";

export default function TermsPage() {
  return (
    <PublicDoc
      kicker="Policy"
      title="Terms of Use"
      lead="These draft Terms govern access to and use of I-STEM Repair, branded RePair on this site."
      draft="Draft. These Terms of Use are not final. They stay unpublished as a finished policy until the operator name, grievance contact, and legal review are filled in."
    >
      {TERMS_SECTIONS.map((section) => (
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
