"use client";

import Link from "next/link";
import PublicDoc from "../../components/PublicDoc";

export default function ReportPage() {
  return (
    <PublicDoc
      kicker="Support"
      title="Report a Concern"
      lead="Use this page for suspected fraud, unlawful listings, account misuse, privacy violations, or security issues on I-STEM Repair."
    >
      <p>
        I-STEM Repair provides platform technical support for sign-in, listing submission, software errors, matching display issues, and other portal functionality. It does not provide technical advice on equipment, recommendations, transaction mediation, payment assistance, refunds, procurement, or repair support.
      </p>
      <p>
        Official support and grievance contacts are not yet published. Placeholder emails and phone numbers are not shown. When approved details exist, they will appear here and in the footer.
      </p>
      <p>
        For an actual exchange dispute, communicate with the other institution and pursue the appropriate independent remedies. I-STEM Repair does not determine the merits of transaction disputes.
      </p>
      <p>
        Read the <Link href="/guidelines">Listing Guidelines</Link>, <Link href="/terms">Terms of Use</Link>, and <Link href="/privacy">Privacy Notice</Link> for the current draft rules.
      </p>
    </PublicDoc>
  );
}
