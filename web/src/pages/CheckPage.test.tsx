import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { EMPTY_FACTS } from "../facts";
import { ownDecisions } from "../history";
import { CheckPage } from "./CheckPage";

const TEXT = "Pay: $19.75 per hour";
const FACTS = { ...EMPTY_FACTS, state: "CA", pay_amount: "19.75", pay_unit: "hour" };
const requests: { path: string; body: unknown }[] = [];

function answer(path: string): [number, unknown] {
  if (path === "/api/samples") return [200, [{ id: "a", title: "Offer letter", shows: "A pass" }]];
  if (path === "/api/samples/a") {
    const evidence = [
      { field: "pay_amount", value: "19.75", quote: "$19.75", start: 5, end: 11, problem: null },
    ];
    const extraction = {
      facts: FACTS,
      evidence,
      warnings: [],
      model: "m",
      prompt_version: "1",
      document_sha256: "a".repeat(64),
    };
    return [200, { text: TEXT, extraction }];
  }
  if (path === "/api/check") {
    const decision = {
      verdict: "needs_info",
      reason: "The answer depends on the industry.",
      required_rate: null,
      effective_rate: "19.75",
      missing: ["industry"],
      assumptions: [],
      rule_ids: [],
    };
    return [200, { record: { id: "1", decision }, citations: { rates: [], rules: [] } }];
  }
  return [503, { detail: "Reading documents needs a model key." }];
}

beforeEach(() => {
  requests.length = 0;
  vi.stubGlobal("fetch", async (request: Request) => {
    const path = new URL(request.url).pathname;
    const body = request.method === "POST" ? await request.clone().json() : null;
    requests.push({ path, body });
    const [status, content] = answer(path);
    return new Response(JSON.stringify(content), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  });
});
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});

it("opens on a sample, checks it, and clears the verdict when a fact changes", async () => {
  const user = userEvent.setup();
  render(<CheckPage />);
  const pay = await screen.findByDisplayValue("19.75");
  expect(screen.getByText("$19.75", { selector: "mark" })).toBeTruthy();

  await user.click(screen.getByRole("button", { name: "Check this pay" }));
  await screen.findByRole("heading", { name: "Cannot say yet" });
  expect(requests.at(-1)?.body).toMatchObject({
    facts: { pay_amount: "19.75", state: "CA" },
    document_sha256: "a".repeat(64),
  });
  expect(ownDecisions()).toEqual(["1"]); // so the public demo can list it for this browser

  await user.click(screen.getByRole("button", { name: "Add: Employer's industry" }));
  expect(document.activeElement).toBe(screen.getByLabelText("Employer's industry"));

  await user.type(pay, "0");
  expect(screen.queryByRole("heading", { name: "Cannot say yet" })).toBeNull();
  expect(screen.getByText("Changed by you")).toBeTruthy();
});

it("explains why a document could not be read, and the form still works", async () => {
  const user = userEvent.setup();
  render(<CheckPage />);
  await user.click(await screen.findByRole("button", { name: "Use your own" }));
  await user.type(screen.getByLabelText("Paste the text"), "Pay is $20");
  await user.click(screen.getByRole("button", { name: "Read this text" }));
  expect((await screen.findByRole("alert")).textContent).toContain("model key");
  const check = await screen.findByRole("button", { name: "Check this pay" });
  expect(check).toHaveProperty("disabled", false);
});
