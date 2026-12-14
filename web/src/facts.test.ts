import { describe, expect, it } from "vitest";
import type { Evidence } from "./api/client";
import { EMPTY_FACTS, FIELDS, readableWarning, segments, toSubmit, withValue } from "./facts";

const quote = (field: string, start: number, end: number, problem: string | null = null) =>
  ({ field, start, end, problem, value: "", quote: "" }) as Evidence;

describe("segments", () => {
  it("keeps the whole text and splits overlapping quotes", () => {
    const text = "Pay is $20 per hour";
    const parts = segments(text, [quote("pay_amount", 7, 10), quote("pay_unit", 7, 19)]);
    expect(parts.map((p) => p.text).join("")).toBe(text);
    expect(parts).toEqual([
      { text: "Pay is ", facts: [] },
      { text: "$20", facts: ["pay_amount", "pay_unit"] },
      { text: " per hour", facts: ["pay_unit"] },
    ]);
  });

  it("counts characters the way Python does", () => {
    const [, marked] = segments("\u{1F44B}\u{1F3FD} $20", [quote("pay_amount", 3, 6)]);
    expect(marked?.text).toBe("$20");
  });

  it("does not mark a quote that failed its check", () => {
    expect(segments("$20", [quote("pay_amount", 0, 3, "not in US dollars")])).toEqual([
      { text: "$20", facts: [] },
    ]);
  });
});

it("shows warnings with the labels people see on the form", () => {
  expect(readableWarning("pay_amount: ignored")).toBe("Pay, US dollars: ignored");
  expect(readableWarning("hours: not weekly")).toBe("Hours per week: not weekly");
});

describe("facts sent to the engine", () => {
  const spec = (name: string) => FIELDS.find((f) => f.name === name)!;

  it("keeps money as text", () => {
    const facts = withValue(EMPTY_FACTS, spec("pay_amount"), " $45,000.10 ");
    expect(toSubmit(facts).pay_amount).toBe("45000.10");
  });

  it("tells no from unknown", () => {
    expect(withValue(EMPTY_FACTS, spec("tipped"), "false").tipped).toBe(false);
    expect(withValue(EMPTY_FACTS, spec("tipped"), "").tipped).toBeNull();
  });

  it("drops answers to questions that are no longer shown", () => {
    const fastFood = {
      ...EMPTY_FACTS,
      state: "CA",
      industry: "fast_food" as const,
      fast_food_chain_over_60: true,
    };
    expect(toSubmit(fastFood).fast_food_chain_over_60).toBe(true);
    expect(toSubmit({ ...fastFood, industry: "other" }).fast_food_chain_over_60).toBeNull();
  });
});
