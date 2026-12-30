export default function FieldLabel({ htmlFor, children, required = false }) {
  return (
    <label htmlFor={htmlFor}>
      {children}
      {required ? <span className="gate-req" aria-hidden="true"> *</span> : null}
    </label>
  );
}
