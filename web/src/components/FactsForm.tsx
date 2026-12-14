import type { Evidence, Facts } from "../api/client";
import { type FactName, type FieldSpec, FIELDS, readValue, supports, withValue } from "../facts";

type Props = {
  facts: Facts;
  original: Facts | null;
  evidence: readonly Evidence[];
  missing: readonly string[];
  busy: boolean;
  onChange: (facts: Facts) => void;
  onFocus: (fact: FactName | null) => void;
  onSubmit: () => void;
};

export function FactsForm(props: Props) {
  const { facts, original, evidence, missing, busy, onChange, onFocus, onSubmit } = props;
  return (
    <form
      className="facts"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <div className="grid">
        {FIELDS.filter((spec) => !spec.shown || spec.shown(facts)).map((spec) => (
          <Field
            key={spec.name}
            spec={spec}
            value={readValue(facts, spec.name)}
            note={noteFor(spec.name, facts, original, evidence)}
            needed={missing.includes(spec.name)}
            onFocus={() => onFocus(spec.name)}
            onBlur={() => onFocus(null)}
            onChange={(text) => onChange(withValue(facts, spec, text))}
          />
        ))}
      </div>
      <button className="primary" disabled={busy}>
        {busy ? "Checking…" : "Check this pay"}
      </button>
    </form>
  );
}

/** Where the value came from, so a person can judge whether to trust it. */
function noteFor(
  name: FactName,
  facts: Facts,
  original: Facts | null,
  evidence: readonly Evidence[],
): string | null {
  if (!original) return null;
  if (readValue(facts, name) !== readValue(original, name)) return "Changed by you";
  const found = evidence.find((e) => supports(e) === name && !e.problem);
  if (readValue(facts, name) !== "") return found ? `“${found.quote}”` : null;
  const rejected = evidence.find((e) => supports(e) === name && e.problem);
  return rejected ? `Not used: ${rejected.problem}` : "Not in the document";
}

type FieldProps = {
  spec: FieldSpec;
  value: string;
  note: string | null;
  needed: boolean;
  onChange: (text: string) => void;
  onFocus: () => void;
  onBlur: () => void;
};

function Field({ spec, value, note, needed, onChange, onFocus, onBlur }: FieldProps) {
  const id = `fact-${spec.name}`;
  const common = {
    id,
    value,
    onFocus,
    onBlur,
    "aria-describedby": `${id}-note`,
    "aria-invalid": needed || undefined,
  };
  return (
    <div className={needed ? "field needed" : "field"}>
      <label htmlFor={id}>{spec.label}</label>
      {spec.kind === "choice" ? (
        <select {...common} onChange={(e) => onChange(e.target.value)}>
          <option value="">Not known</option>
          {spec.options?.map(([option, label]) => (
            <option key={option} value={option}>
              {label}
            </option>
          ))}
        </select>
      ) : (
        <input
          {...common}
          type={spec.kind === "date" ? "date" : "text"}
          inputMode={spec.kind === "number" ? "decimal" : undefined}
          placeholder="Not known"
          autoComplete="off"
          onChange={(e) => onChange(e.target.value)}
        />
      )}
      <small id={`${id}-note`}>
        {needed ? "Needed to settle the answer" : (note ?? spec.hint)}
      </small>
    </div>
  );
}
