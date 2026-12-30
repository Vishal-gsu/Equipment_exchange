"use client";

import PublicDoc from "../../components/PublicDoc";
import { FAQ_GROUPS } from "../../lib/faqCopy";

export default function FaqPage() {
  return (
    <PublicDoc
      kicker="Help"
      title="Frequently asked questions"
      lead="Answers about I-STEM Repair, the institution-to-institution listing and contact platform branded RePair on this site."
    >
      {FAQ_GROUPS.map((group) => (
        <section key={group.title} className="gate-faq-group">
          <h2>{group.title}</h2>
          {group.items.map((item) => (
            <details key={item.q} className="gate-faq">
              <summary>{item.q}</summary>
              <p>{item.a}</p>
            </details>
          ))}
        </section>
      ))}
    </PublicDoc>
  );
}
