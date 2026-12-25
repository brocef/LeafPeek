// The message that tells whoever runs the app of something new: numbers and fixed words alone.
import { expect, it } from "vitest";
import { newsWords, type News } from "../../shared/feedback-telling.ts";

const READ = " To read it: `npm run site -- feedback`";

it.each<[News, string]>([
  [{ problem: 2, idea: 1 }, "2 problems, 1 idea"],
  [{ problem: 1, idea: 2 }, "1 problem, 2 ideas"],
  [{ problem: 1 }, "1 problem"],
  [{ idea: 12 }, "12 ideas"],
])("for %j", (news, numbers) => {
  expect(newsWords(news, true)).toBe(`LeafPeek: something new has come in: ${numbers}.${READ}`);
});

it("on a copy of the app without the command, which is for the official site alone", () => {
  expect(newsWords({ problem: 2, idea: 1 }, false)).toBe("LeafPeek: something new has come in: 2 problems, 1 idea.");
});
