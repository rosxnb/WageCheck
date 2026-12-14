import type { Evidence, Facts } from "./api/client";

export type FactName = keyof Facts;
export type Option = readonly [value: string, label: string];

const YES_NO: readonly Option[] = [
  ["true", "Yes"],
  ["false", "No"],
];

export type FieldSpec = {
  name: FactName;
  label: string;
  hint?: string;
  kind: "text" | "number" | "date" | "choice";
  options?: readonly Option[];
  /** Hidden when the answer could not matter, for the same reason the engine does not ask. */
  shown?: (facts: Facts) => boolean;
};

const STATES =
  "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split(
    " ",
  );
const inCalifornia = (facts: Facts) => facts.state === "CA";
const maybeCalifornia = (facts: Facts) => facts.state == null || inCalifornia(facts);

export const FIELDS: readonly FieldSpec[] = [
  { name: "pay_amount", label: "Pay, US dollars", hint: "Before tax, without tips", kind: "number" },
  {
    name: "pay_unit",
    label: "Paid per",
    kind: "choice",
    options: [
      ["hour", "Hour"],
      ["week", "Week"],
      ["biweek", "Two weeks"],
      ["semimonth", "Half month"],
      ["month", "Month"],
      ["year", "Year"],
    ],
  },
  { name: "hours_per_week", label: "Hours per week", kind: "number" },
  { name: "work_date", label: "Date of the work", hint: "Decides which rate applies", kind: "date" },
  {
    name: "state",
    label: "State",
    hint: "Where the work is done",
    kind: "choice",
    options: STATES.map((s) => [s, s] as const),
  },
  { name: "city", label: "City", kind: "text", shown: maybeCalifornia },
  {
    name: "hours_in_city",
    label: "Weekly hours in that city",
    kind: "number",
    shown: maybeCalifornia,
  },
  {
    name: "classification",
    label: "Classification",
    hint: "What the employer says",
    kind: "choice",
    options: [
      ["nonexempt", "Nonexempt"],
      ["exempt", "Exempt"],
      ["contractor", "Contractor"],
    ],
  },
  {
    name: "industry",
    label: "Employer's industry",
    kind: "choice",
    options: [
      ["other", "Other"],
      ["fast_food", "Fast food"],
      ["health_care", "Health care"],
      ["agriculture", "Farm work"],
      ["hospitality", "Hotel, event center or park"],
    ],
  },
  {
    name: "fast_food_chain_over_60",
    label: "Chain has more than 60 US locations",
    kind: "choice",
    options: YES_NO,
    shown: (f) => inCalifornia(f) && f.industry === "fast_food",
  },
  {
    name: "health_facility",
    label: "Type of facility",
    kind: "choice",
    options: [
      ["large_system", "Hospital or system with 10,000+ staff"],
      ["dialysis", "Dialysis clinic"],
      ["safety_net", "Safety net hospital"],
      ["community_clinic", "Community or rural clinic"],
      ["county_run", "Run by a county"],
      ["other_covered", "Other covered facility"],
      ["not_covered", "Not covered by the health care rate"],
    ],
    shown: (f) => inCalifornia(f) && f.industry === "health_care",
  },
  {
    name: "agricultural_job_order",
    label: "Under an approved out-of-state job order",
    kind: "choice",
    options: YES_NO,
    shown: (f) => inCalifornia(f) && f.industry === "agriculture",
  },
  {
    name: "tipped",
    label: "Worker gets tips",
    kind: "choice",
    options: YES_NO,
    shown: (f) => f.state != null && !inCalifornia(f),
  },
];

export const EMPTY_FACTS = Object.fromEntries(FIELDS.map((f) => [f.name, null])) as Facts;

export const labelOf = (name: string) => FIELDS.find((f) => f.name === name)?.label ?? name;

/** Every value is kept as text, so money never passes through a floating point number. */
export function readValue(facts: Facts, name: FactName): string {
  const value = facts[name];
  return value == null ? "" : String(value);
}

export function withValue(facts: Facts, spec: FieldSpec, text: string): Facts {
  const value = text.trim() === "" ? null : spec.options === YES_NO ? text === "true" : text;
  return { ...facts, [spec.name]: value };
}

/** Facts for the engine: tidy text, and no leftovers from fields that are now hidden. */
export function toSubmit(facts: Facts): Facts {
  const entries = FIELDS.map((spec) => {
    const value = facts[spec.name];
    if (spec.shown && !spec.shown(facts)) return [spec.name, null];
    if (typeof value !== "string") return [spec.name, value];
    const text = value.trim();
    return [spec.name, spec.kind === "number" ? text.replace(/[$,]/g, "") : text];
  });
  return Object.fromEntries(entries) as Facts;
}

/** Which engine fact a piece of evidence supports. Some facts are worked out from several. */
const SUPPORTS: Record<string, FactName> = {
  hours: "hours_per_week",
  hours_unit: "hours_per_week",
  days_per_week: "hours_per_week",
  works_only_in_city: "hours_in_city",
  chain_locations: "fast_food_chain_over_60",
};
export const supports = (evidence: Evidence): FactName =>
  SUPPORTS[evidence.field] ?? (evidence.field as FactName);

/** Warnings start with the API's field name. People see the label of the field on the form. */
export const readableWarning = (warning: string) =>
  warning.replace(/^(\w+): /, (_, field: string) => `${labelOf(SUPPORTS[field] ?? field)}: `);

export type Segment = { text: string; facts: FactName[] };

/** Splits the document where highlights start and end, so overlapping quotes still work. */
export function segments(text: string, evidence: readonly Evidence[]): Segment[] {
  // Python counts characters and JavaScript counts UTF-16 units, so index by character.
  const characters = Array.from(text);
  const used = evidence.filter((e) => e.problem == null && e.start != null && e.end != null);
  const cuts = new Set([0, characters.length, ...used.flatMap((e) => [e.start!, e.end!])]);
  const points = [...cuts].sort((a, b) => a - b);
  return points.slice(0, -1).map((start, i) => {
    const end = points[i + 1]!;
    const facts = used.filter((e) => e.start! <= start && e.end! >= end).map(supports);
    return { text: characters.slice(start, end).join(""), facts: [...new Set(facts)] };
  });
}
