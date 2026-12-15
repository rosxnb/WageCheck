import { api, type Decision, type Facts } from "../api/client";
import { VERDICTS, VerdictPanel, VerdictTag } from "../components/VerdictPanel";
import { FIELDS, readValue } from "../facts";
import { ownDecisions } from "../history";
import { useLoad } from "../hooks";

const when = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

function summary(facts: Facts): string {
  const pay = facts.pay_amount != null ? `$${facts.pay_amount}` : "Unknown pay";
  const unit = facts.pay_unit ? ` per ${facts.pay_unit}` : "";
  const place = [facts.city, facts.state].filter(Boolean).join(", ");
  return `${pay}${unit}${place && `, ${place}`}`;
}

export function DecisionsPage({ demo }: { demo: boolean }) {
  // The public demo lists only this browser's decisions, never another visitor's.
  const { data, error } = useLoad(
    () => api.decisions(demo ? ownDecisions() : undefined),
    `${demo}`,
  );
  return (
    <>
      <section className="intro">
        <h1>Past decisions</h1>
        <p>
          Every check is recorded with its facts and the rules it used. Nothing here can be edited
          or deleted, and the documents themselves are never stored.
          {demo && " In this public demo you see only the checks made in this browser."}
        </p>
      </section>
      {error && <p className="notice bad">{error}</p>}
      {data?.length === 0 && (
        <p className="notice">
          Nothing recorded yet. <a href="#/">Check some pay</a>
        </p>
      )}
      {data && data.length > 0 && (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Checked</th>
                <th>Verdict</th>
                <th>Pay</th>
                <th>Date of the work</th>
              </tr>
            </thead>
            <tbody>
              {data.map((record) => (
                <tr key={record.id}>
                  <td>
                    <a href={`#/decisions/${record.id}`}>{when(record.created_at)}</a>
                  </td>
                  <td>
                    <VerdictTag verdict={record.decision.verdict} />
                  </td>
                  <td>{summary(record.facts)}</td>
                  <td>{record.facts.work_date ?? "Not known"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

function differences(before: Decision, now: Decision): string {
  if (before.verdict !== now.verdict) {
    return `The verdict would now be “${VERDICTS[now.verdict].title}”. ${now.reason}`;
  }
  return "The verdict is the same, but the rates, reason or sources behind it have changed.";
}

export function DecisionPage({ id }: { id: string }) {
  const { data, error } = useLoad(() => api.decision(id), id);
  if (error) return <p className="notice bad">{error}</p>;
  if (!data) return <p className="notice">Loading…</p>;
  const { record, replay, citations } = data;
  const changed = [replay.engine_changed && "the engine", replay.rules_changed && "the rule data"]
    .filter(Boolean)
    .join(" and ");
  return (
    <>
      <section className="intro">
        <p>
          <a href="#/decisions">Past decisions</a>
        </p>
        <h1>{summary(record.facts)}</h1>
        <p>Checked {when(record.created_at)}</p>
      </section>
      <p className={replay.same ? "notice good" : "notice bad"}>
        {replay.same
          ? "Run again just now with today's rules: same decision."
          : differences(replay.recorded, replay.now)}
        {changed && ` Since then, ${changed} changed.`}
      </p>
      <VerdictPanel decision={record.decision} citations={citations} />
      <section className="columns">
        <h2>Facts used</h2>
        <dl>
          {FIELDS.filter((spec) => record.facts[spec.name] != null).map((spec) => {
            const value = readValue(record.facts, spec.name);
            const label = spec.options?.find(([option]) => option === value)?.[1];
            return (
              <div key={spec.name}>
                <dt>{spec.label}</dt>
                <dd>{label ?? value}</dd>
              </div>
            );
          })}
          {record.extraction_model && (
            <div>
              <dt>Document read by</dt>
              <dd>{record.extraction_model}</dd>
            </div>
          )}
          <div>
            <dt>Engine version</dt>
            <dd>{record.engine_version}</dd>
          </div>
        </dl>
      </section>
    </>
  );
}
