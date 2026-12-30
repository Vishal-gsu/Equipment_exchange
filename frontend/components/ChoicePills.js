export default function ChoicePills({ value, options, onChange, label }) {
  return (
    <div className="gate-pills" role="group" aria-label={label}>
      {options.map(([id, text]) => (
        <button
          key={id}
          type="button"
          className={`gate-pill${value === id ? " is-on" : ""}`}
          aria-pressed={value === id}
          onClick={() => onChange(id)}
        >
          {text}
        </button>
      ))}
    </div>
  );
}
