import { afterEach, expect, it } from "vitest";
import { ownDecisions, rememberDecision } from "./history";

afterEach(() => localStorage.clear());

it("remembers decisions newest first", () => {
  rememberDecision("a");
  rememberDecision("b");
  expect(ownDecisions()).toEqual(["b", "a"]);
});

it("treats damaged storage as an empty history", () => {
  localStorage.setItem("wagecheck.decisions", "{not json");
  expect(ownDecisions()).toEqual([]);
  localStorage.setItem("wagecheck.decisions", JSON.stringify([1, "a"]));
  expect(ownDecisions()).toEqual(["a"]);
});
