// What the page for problems and suggestions says of the AI assistant, beside the mark that goes along with a problem, and of a picture before it is sent.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { FeedbackPage } from "../../app/(player)/Feedback.tsx";
import { PicturePart } from "../../app/(player)/ReportPicture.tsx";
import { ReportPicture, type PictureState } from "../../app/(player)/report-picture.ts";
import { Feedback } from "../../app/(player)/send-feedback.ts";

const SAYS = 'An AI assistant from Anthropic may read it too, and see the picture if you add one, to help find the fault. <a href="/privacy" target="_blank" rel="noopener">Our Privacy Policy says what it gets.</a>';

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

const PIXELS = new Uint8ClampedArray(4), TAKEN = { step: "taken", picture: { taken: true, width: 1, height: 1, covered: PIXELS, nearlyWhole: PIXELS, found: true, view: null, look: null }, frame: null, covers: [] } as const;
const pageOf = (state: PictureState) => {
  const picture = new ReportPicture({ sharing: () => true, takePicture: async () => { throw new Error("not asked"); }, tellTaken: () => {}, png: async () => new Blob() });
  return renderToStaticMarkup(createElement(PicturePart, { picture, state, part: "part", closed: false, leftOut: false, tooLarge: false }));
};
it.each<[PictureState, boolean, boolean]>([[{ step: "closed" }, false, false], [{ step: "asks", wrong: null }, true, false], [{ step: "counts", left: 3 }, true, false], [{ ...TAKEN, adds: false }, true, true], [{ ...TAKEN, adds: true }, true, true]])(
  "of a picture, %o: the Privacy Policy about how long it is kept is linked: %s; the player is told to look at it in its real size: %s", (state, linked, look) => {
    const page = pageOf(state);
    expect(page.includes('after 28 days at the latest. You can delete it yourself in your profile. <a href="/privacy" target="_blank" rel="noopener">The Privacy Policy says when it can take longer.</a>')).toBe(linked);
    expect(/look all over it in its real size\..*<button[^>]*>Show it in its real size</.test(page)).toBe(look);
  });

it("says that the covered picture shows nothing, and what the player can do, until they have drawn a frame", () => {
  const EMPTY = "The covered picture shows nothing. Draw a frame yourself, or send the report without a picture.", NAMES = "LeafPeek has covered no names here";
  const nothing = { ...TAKEN, picture: { ...TAKEN.picture, found: false } };
  const says = (state: PictureState) => [EMPTY, NAMES].map((one) => pageOf(state).includes(one));
  expect(says({ ...nothing, adds: true })).toEqual([true, true]);
  expect(says({ ...nothing, adds: false, frame: [0, 0, 1, 1] })).toEqual([false, true]);
  expect(says({ ...TAKEN, adds: true })).toEqual([false, false]);
});
