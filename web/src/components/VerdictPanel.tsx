import type { Citations, Decision, Verdict } from "../api/client";
import { labelOf } from "../facts";

export const VERDICTS: Record<Verdict, { title: string; short: string }> = {
  pass: { title: "Meets the minimum wage", short: "Pass" },
  violation: { title: "Below the minimum wage", short: "Violation" },
  needs_info: { title: "Cannot say yet", short: "Needs info" },
  escalate: { title: "Needs a person to decide", short: "Escalate" },
};

export function VerdictTag({ verdict }: { verdict: Verdict }) {
  return <span className={`tag ${verdict}`}>{VERDICTS[verdict].short}</span>;
}

type Props = {
  decision: Decision;
  citations: Citations;
  onMissing?: (fact: string) => void;
};

export function VerdictPanel({ decision, citations, onMissing }: Props) {
  const { verdict, reason, effective_rate, required_rate } = decision;
  return (
    <article className={`verdict ${verdict}`}>
      <div className="ruling">
        <h2>{VERDICTS[verdict].title}</h2>
        <p>{reason}</p>
        {effective_rate != null && (
          <dl>
            <div>
              <dt>Paid per hour</dt>
              <dd>${effective_rate}</dd>
            </div>
            {required_rate != null && (
              <div>
                <dt>Required</dt>
                <dd>${required_rate}</dd>
              </div>
            )}
          </dl>
        )}
        {onMissing && decision.missing.length > 0 && (
          <p className="asks">
            {decision.missing.map((name) => (
              <button key={name} type="button" onClick={() => onMissing(name)}>
                Add: {labelOf(name)}
              </button>
            ))}
          </p>
        )}
      </div>

      {decision.assumptions.length > 0 && (
        <section>
          <h3>This assumes</h3>
          <ul>
            {decision.assumptions.map((assumption) => (
              <li key={assumption}>{assumption}</li>
            ))}
          </ul>
        </section>
      )}

      {(citations.rates.length > 0 || citations.rules.length > 0) && (
        <section>
          <h3>Sources</h3>
          <ul className="sources">
            {citations.rates.map((rate) => (
              <SourceItem
                key={rate.id}
                {...rate}
                title={`${rate.title}: $${rate.rate} from ${rate.effective}`}
              />
            ))}
            {citations.rules.map((rule) => (
              <SourceItem key={rule.id} title={rule.conclusion} {...rule} />
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}

type SourceProps = {
  title: string;
  quote: string;
  source: string;
  url: string;
  checked: string;
  reviewed_by: string;
};

export function SourceItem({ title, quote, source, url, checked, reviewed_by }: SourceProps) {
  return (
    <li>
      <details>
        <summary>{title}</summary>
        <blockquote>{quote}</blockquote>
        <p>
          <a href={url} target="_blank" rel="noreferrer">
            {source}
          </a>
          . Checked {checked}. {reviewed_by ? `Reviewed by ${reviewed_by}.` : "Not yet reviewed."}
        </p>
      </details>
    </li>
  );
}
