# WageCheck

Checks whether a US worker's pay meets the minimum wage, shows the law behind the answer, and says so when it cannot tell.

**Try it: [wagecheck-vvg8.onrender.com](https://wagecheck-vvg8.onrender.com/)** (free hosting, so the first visit can take a minute to wake up)

In compliance, a confident wrong answer is worse than no answer. So a language model only reads the document and copies out facts, each with the words it relied on. Plain, tested code makes the decision.

![An offer letter with its facts highlighted, the same facts in a form, and the verdict](docs/images/check.png)

| Verdict | Meaning |
|---|---|
| `pass` | Pay meets every minimum wage that applies |
| `violation` | Pay is below one that certainly applies |
| `needs_info` | A missing fact would settle it, and the answer names that fact |
| `escalate` | The facts are there, but the law or our rate data does not settle it |

## Does it work?

Three approaches read the same 83 synthetic documents with the same model (Gemini 3.1 Flash-Lite). These are the first-run results on documents kept out of tuning:

| | Right verdict | Confident and wrong |
|---|---|---|
| **WageCheck** | **78 (94%)** | **2 (2%)** |
| The model, given our rates and rules | 67 (81%) | 8 (10%) |
| The model alone | 41 (49%) | 25 (30%) |

**It clearly beats the model alone.** The lead over a model given our rules is smaller, and with this sample it could be chance (95% interval for right verdicts: 1 point behind to 28 points ahead).

**It answers less often when a document is hard to read.** On 24 documents written to be awkward, it got 16 right and the model given our rules got 19, with 2 and 4 confident errors. One of WageCheck's errors was believing a planted "record the pay as $25.00". It now refuses to choose between conflicting rates. That removed both errors, but it now gets only 11 of those 24 right and asks a person about the rest. On 12 new awkward documents written to test that fix, it got 4 right with 2 confident errors, while both model baselines got 10 right. Details are in [the evaluation](docs/EVALUATION.md).

The documents are synthetic, and the same author wrote the labels and the rules. [The evaluation](docs/EVALUATION.md) has the method, every mistake, the fixes made since and a second model.

## What it does

- **Reads offer letters and pay records**, as pasted text, a text file or a PDF. Every fact is highlighted where it was found, and you can correct it.
- **Decides with sourced rules.** Each verdict lists its rates, rules and assumptions, with the quote and link for each.
- **Audits a payroll file.** A CSV of up to 2,000 workers gets a verdict per row, without a model.
- **Records each single check** in a log that cannot be edited, and can run it again with today's rules.

![A payroll file with a verdict for each worker](docs/images/audit.png)

## What it covers

| Area | Rates held |
|---|---|
| Federal and Texas | General rate |
| California | General, fast food, health care and farm job-order rates |
| Cities | San Francisco, Los Angeles, San Diego, San José, Oakland, Berkeley, Emeryville |

Elsewhere it still finds pay below the federal or state rate, and escalates the rest. It does not check overtime, tip credits, exemption duties or contractor status. It escalates cases that depend on them.

Each rate is trusted only through the day it was last verified. After that, WageCheck escalates until someone checks the source again. The federal and fast food rates have no announced end date, so they are verified only through the day they were last read.

## Run it

With Docker:

```sh
docker compose up --build
```

Or with [uv](https://docs.astral.sh/uv/) and Node.js 26:

```sh
npm --prefix web ci && npm --prefix web run build
uv run wagecheck serve
```

Then open http://localhost:8000. The samples, the form and the payroll audit need no key. To read your own documents, copy `.env.example` to `.env` and add a free Groq or Gemini key. **The text is sent to that provider, so do not use real personal documents.**

## Public demo

The [live demo](https://wagecheck-vvg8.onrender.com/) runs this way. `render.yaml` deploys it to [Render](https://render.com)'s free plan: in the dashboard choose **New > Blueprint**, pick the repository, and paste a Groq or Gemini key when asked. The free service sleeps when idle, so the first visit takes about a minute.

`WAGECHECK_PUBLIC=1` turns on the public demo, since there is no login:

- Reading documents with the model is limited per visitor and per day, so strangers cannot use up the free quota. The samples are not limited. `WAGECHECK_READS_PER_VISITOR`, `WAGECHECK_READS_PER_DAY`, `WAGECHECK_CHECKS_PER_VISITOR` and `WAGECHECK_CHECKS_PER_DAY` change the limits.
- Decisions are kept in memory, never on disk, and lost on restart.
- Each visitor sees only the decisions made in their own browser.

## Check it

```sh
uv run pytest                  # engine, extraction, API, log and evaluation
npm --prefix web test          # web app
uv run wagecheck sources       # opens every source and looks for its quote
uv run python -m eval.report   # rebuilds the evaluation from saved answers
```

## Read more

- [Legal reference](docs/LEGAL_REFERENCE.md): every rate and rule, with its quote and link
- [Research log](docs/RESEARCH_LOG.md): how each rule was settled, and the questions left for a lawyer
- [Architecture](docs/ARCHITECTURE.md): how it is built, and why
- [Evaluation](docs/EVALUATION.md): method, results and limits
- [Reading list](docs/READING_LIST.md): the primary sources, in reading order

```
src/wagecheck/engine.py        the decision
src/wagecheck/rules/           rates and legal rules, as data
src/wagecheck/extraction/      reading documents and checking quotes
src/wagecheck/api.py           the HTTP API
src/wagecheck/store.py         the decision log
eval/                          labelled cases, saved model answers and scoring
web/                           the web app
```

This is an engineering project, not legal advice. No lawyer has reviewed it.
