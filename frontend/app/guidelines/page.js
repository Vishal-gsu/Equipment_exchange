"use client";

import PublicDoc from "../../components/PublicDoc";
import { GUIDELINES } from "../../lib/legalCopy";

export default function GuidelinesPage() {
  return (
    <PublicDoc
      kicker="Policy"
      title="Listing Guidelines"
      lead="Use these rules when listing or requesting scientific equipment components on I-STEM Repair."
    >
      {GUIDELINES.map((paragraph) => (
        <p key={paragraph}>{paragraph}</p>
      ))}
    </PublicDoc>
  );
}
