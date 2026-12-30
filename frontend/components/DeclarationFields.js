"use client";

import Link from "next/link";

export function DeclarationCheck({ id, checked, onChange, children }) {
  return (
    <label className="gate-check gate-declare" htmlFor={id}>
      <input
        id={id}
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        required
      />
      <span>{children}</span>
    </label>
  );
}

export function PrivacyNotice() {
  return (
    <p className="gate-quiet">
      Read how I-STEM Repair processes account, listing and contact-request information in the{" "}
      <Link href="/privacy">Privacy Notice</Link>.
    </p>
  );
}
