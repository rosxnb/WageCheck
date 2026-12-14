import { useState } from "react";
import { api, type Audit, type Verdict } from "../api/client";
import { VERDICTS, VerdictTag } from "../components/VerdictPanel";
import { FIELDS } from "../facts";
import { useTask } from "../hooks";

const EXAMPLE = `worker,work_date,state,city,hours_per_week,hours_in_city,pay_amount,pay_unit,classification,industry,tipped,fast_food_chain_over_60
W-101,2026-12-01,CA,San Francisco,40,40,21.50,hour,nonexempt,other,,
W-102,2026-12-01,CA,San Francisco,40,40,18.75,hour,nonexempt,other,,
W-103,2026-12-01,CA,Los Angeles,40,40,3300,month,nonexempt,other,,
W-104,2026-12-01,CA,San Diego,25,25,19.00,hour,nonexempt,fast_food,,true
W-105,2026-12-01,CA,Fresno,40,40,17.50,hour,nonexempt,other,,
W-106,2026-12-01,TX,Dallas,30,,2.13,hour,nonexempt,other,true,
W-107,2026-12-01,TX,Austin,40,,16.00,hour,nonexempt,other,false,
W-108,2026-12-01,CA,San Francisco,40,40,20.00,hour,,other,,
`;

const ORDER: Verdict[] = ["violation", "needs_info", "escalate", "pass"];

function download(content: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(content);
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}

export function AuditPage() {
  const audit = useTask<Audit>();
  const exporting = useTask<Blob>();
  const [file, setFile] = useState<File | null>(null);
  const [only, setOnly] = useState<Verdict | null>(null);

  function open(next: File) {
    setFile(next);
    setOnly(null);
    void audit.run(() => api.audit(next));
  }

  async function save() {
    if (!file) return;
    const result = await exporting.run(() => api.auditExport(file));
    if (result) download(result, `checked-${file.name}`);
  }

  const rows = audit.data?.rows.filter((row) => !only || row.decision?.verdict === only) ?? [];

  return (
    <>
      <section className="intro">
        <h1>Check a whole payroll</h1>
        <p>
          One worker per row. The same rules run on every row, no model is involved, and the file
          is not stored.
        </p>
        <div className="actions">
          <label className="file primary">
            Open a CSV file
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => {
                const next = event.target.files?.[0];
                event.target.value = "";
                if (next) open(next);
              }}
            />
          </label>
          <button type="button" onClick={() => open(new File([EXAMPLE], "example.csv"))}>
            Try the example
          </button>
          <button
            type="button"
            className="plain"
            onClick={() => download(new Blob([EXAMPLE], { type: "text/csv" }), "example.csv")}
          >
            Download the example
          </button>
        </div>
      </section>

      {audit.busy && <p className="notice">Checking…</p>}
      {(audit.error ?? exporting.error) && (
        <p className="notice bad" role="alert">
          {audit.error ?? exporting.error}
        </p>
      )}

      {audit.data ? (
        <section>
          <div className="counts" role="group" aria-label="Filter by verdict">
            {ORDER.map((verdict) => (
              <button
                key={verdict}
                type="button"
                className={verdict}
                aria-pressed={only === verdict}
                onClick={() => setOnly(only === verdict ? null : verdict)}
              >
                <b>{audit.data!.counts[verdict] ?? 0}</b>
                {VERDICTS[verdict].short}
              </button>
            ))}
          </div>
          <div className="heading">
            <h2>
              {only ? `${rows.length} of ${audit.data.rows.length}` : audit.data.rows.length} rows
              {audit.data.errors > 0 && `, ${audit.data.errors} could not be read`}
            </h2>
            <button type="button" disabled={exporting.busy} onClick={save}>
              Download results
            </button>
          </div>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Worker</th>
                  <th>Verdict</th>
                  <th className="number">Paid</th>
                  <th className="number">Required</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.line}>
                    <td>{row.worker || `Line ${row.line}`}</td>
                    <td>
                      {row.decision ? (
                        <VerdictTag verdict={row.decision.verdict} />
                      ) : (
                        <span className="tag">Unreadable</span>
                      )}
                    </td>
                    <td className="number">
                      {row.decision?.effective_rate && `$${row.decision.effective_rate}`}
                    </td>
                    <td className="number">
                      {row.decision?.required_rate && `$${row.decision.required_rate}`}
                    </td>
                    <td>{row.decision?.reason ?? row.error}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : (
        <section className="columns">
          <h2>Columns</h2>
          <p>
            <code>worker</code> is required. Leave a cell empty when you do not know. An unknown
            column name is refused, so a typo cannot hide a fact.
          </p>
          <dl>
            {FIELDS.map((spec) => (
              <div key={spec.name}>
                <dt>
                  <code>{spec.name}</code>
                </dt>
                <dd>
                  {spec.label}
                  {spec.options &&
                    spec.name !== "state" &&
                    `: ${spec.options.map(([value]) => value).join(", ")}`}
                  {spec.kind === "date" && ": YYYY-MM-DD"}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </>
  );
}
