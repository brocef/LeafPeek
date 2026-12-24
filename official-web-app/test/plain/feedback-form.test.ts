// What the page for problems and suggestions says of the AI assistant, beside the mark that goes along with a problem.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { FeedbackPage } from "../../app/(player)/Feedback.tsx";
import { Feedback } from "../../app/(player)/send-feedback.ts";

const SAYS = 'An AI assistant from Anthropic may read it too, and see the picture if you add one, to help find the fault. <a href="/privacy" target="_blank" rel="noopener">Our privacy notice says what it gets.</a>';

it.each([[true, "problem", true], [true, "idea", false], [false, "problem", false], [false, "idea", false]] as const)("official site: %s, %s: it is said: %s", (official, kind, said) => {
  const feedback = new Feedback("the-account");
  feedback.open({ official, site: "abc", reader: null, browser: "A browser", stage: "before", trouble: null, view: null, look: null, lines: [] });
  feedback.choose(kind);
  const page = renderToStaticMarkup(createElement(FeedbackPage, { feedback, state: feedback.current(), part: "part" }));
  expect(page).toContain("Whoever runs LeafPeek reads it.");
  expect(page.includes(SAYS)).toBe(said);
  expect(page.includes("Anthropic")).toBe(said);
  expect(page.includes("Add a picture")).toBe(kind === "problem");
  expect(page.includes("A picture goes earlier.")).toBe(kind === "problem");
  expect(page.includes("ai_may_read")).toBe(said); // the mark stands in the details that the page shows
});
