import { useEffect, useRef, useState } from "react";
import { api, type CheckResponse, type ExtractedDocument, type Facts } from "../api/client";
import { DocumentView } from "../components/DocumentView";
import { FactsForm } from "../components/FactsForm";
import { VerdictPanel } from "../components/VerdictPanel";
import { EMPTY_FACTS, type FactName, readableWarning, toSubmit } from "../facts";
import { rememberDecision } from "../history";
import { useLoad, useTask } from "../hooks";

const focusFact = (name: string) => document.getElementById(`fact-${name}`)?.focus();

export function CheckPage() {
  const samples = useLoad(api.samples);
  const reading = useTask<ExtractedDocument>();
  const checking = useTask<CheckResponse>();
  const [facts, setFacts] = useState<Facts>(EMPTY_FACTS);
  const [active, setActive] = useState<FactName | null>(null);
  const [draft, setDraft] = useState("");
  const [sample, setSample] = useState<string | null>(null);
  const verdict = useRef<HTMLDivElement>(null);

  async function read(work: () => Promise<ExtractedDocument>, sampleId: string | null = null) {
    setSample(sampleId);
    checking.clear();
    setFacts(EMPTY_FACTS);
    const result = await reading.run(work);
    if (result) setFacts(result.extraction.facts);
  }

  // Open on a worked example instead of an empty form.
  const first = samples.data?.[0]?.id;
  const opened = useRef(false);
  useEffect(() => {
    if (!first || opened.current) return;
    opened.current = true;
    void read(() => api.sample(first), first);
  });

  function startOver() {
    reading.clear();
    checking.clear();
    setFacts(EMPTY_FACTS);
    setSample(null);
  }

  async function submit() {
    const extraction = reading.data?.extraction;
    const result = await checking.run(() => api.check(toSubmit(facts), extraction));
    if (!result) return;
    rememberDecision(result.record.id);
    verdict.current?.scrollIntoView?.({ block: "nearest", behavior: "smooth" });
  }

  const extraction = reading.data?.extraction;
  const decision = checking.data?.record.decision;

  return (
    <>
      <section className="intro">
        <h1>Is this pay legal?</h1>
        <p>
          Open an offer letter or pay record. WageCheck marks the facts it finds, you correct them,
          and fixed rules decide. The model that reads the document never gives the verdict.
        </p>
        <div className="samples" role="group" aria-label="Sample documents">
          {samples.data?.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={item.id === sample}
              onClick={() => read(() => api.sample(item.id), item.id)}
            >
              <b>{item.title}</b>
              {item.shows}
            </button>
          ))}
        </div>
        {samples.error && <p className="notice bad">{samples.error}</p>}
      </section>

      <div className="desk">
        <section aria-labelledby="document-title">
          <div className="heading">
            <h2 id="document-title">Document</h2>
            {reading.data && (
              <button type="button" className="plain" onClick={startOver}>
                Use your own
              </button>
            )}
          </div>
          {reading.data && extraction ? (
            <>
              <DocumentView
                text={reading.data.text}
                evidence={extraction.evidence}
                active={active}
                onPick={focusFact}
              />
              {extraction.warnings.length > 0 && (
                <ul className="notice">
                  {extraction.warnings.map((warning) => (
                    <li key={warning}>{readableWarning(warning)}</li>
                  ))}
                </ul>
              )}
            </>
          ) : (
            <div className="own">
              <label htmlFor="own-text">Paste the text</label>
              <textarea
                id="own-text"
                value={draft}
                maxLength={30000}
                disabled={reading.busy}
                onChange={(event) => setDraft(event.target.value)}
              />
              <div className="actions">
                <button
                  type="button"
                  className="primary"
                  disabled={reading.busy || draft.trim() === ""}
                  onClick={() => read(() => api.extractText(draft))}
                >
                  {reading.busy ? "Reading…" : "Read this text"}
                </button>
                <label className="file">
                  Or open a PDF or text file
                  <input
                    type="file"
                    accept=".pdf,.txt,application/pdf,text/plain"
                    disabled={reading.busy}
                    onChange={(event) => {
                      const file = event.target.files?.[0];
                      event.target.value = "";
                      if (file) void read(() => api.extractFile(file));
                    }}
                  />
                </label>
              </div>
              <small>
                The text is sent to a free Groq or Gemini model, which may keep it. Do not use real
                personal documents. You can also skip this and fill in the facts by hand.
              </small>
            </div>
          )}
          {reading.error && (
            <p className="notice bad" role="alert">
              {reading.error}
            </p>
          )}
        </section>

        <section aria-labelledby="facts-title">
          <div className="heading">
            <h2 id="facts-title">Facts</h2>
          </div>
          <FactsForm
            facts={facts}
            original={extraction?.facts ?? null}
            evidence={extraction?.evidence ?? []}
            missing={decision?.missing ?? []}
            busy={checking.busy || reading.busy}
            onChange={(next) => {
              setFacts(next);
              checking.clear(); // a verdict must never sit beside facts it was not based on
            }}
            onFocus={setActive}
            onSubmit={submit}
          />
        </section>
      </div>

      <div ref={verdict} aria-live="polite">
        {checking.error && <p className="notice bad">{checking.error}</p>}
        {checking.data && (
          <VerdictPanel
            decision={checking.data.record.decision}
            citations={checking.data.citations}
            onMissing={focusFact}
          />
        )}
      </div>
    </>
  );
}
