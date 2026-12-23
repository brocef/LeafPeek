// The news that an answer tells a page. A page that is open during an update is of the version before, so each header that a version ever sent
// stands here word for word: change none, only add. A line may go two versions after the server stopped sending it.
import { expect, it } from "vitest";
import { newsHeader, readNews, type News } from "../../shared/news.ts";

const SENT: [string, News][] = [
  ['{"account":"Ab3_-6789012345678901x","version":"0123456789ab"}', { account: "Ab3_-6789012345678901x", version: "0123456789ab" }],
  ['{"account":null,"version":"0123456789ab"}', { account: null, version: "0123456789ab" }],
];
const answer = (text?: string, status = 204) => new Response(null, { status, headers: text === undefined ? {} : { "leafpeek-news": text } });

it.each(SENT)("%s is written so, and read from an answer of any status", (text, news) => {
  expect(newsHeader(news)).toEqual({ "leafpeek-news": text });
  for (const status of [200, 204, 401, 500]) expect(readNews(answer(text, status))).toEqual(news);
});

it("a field that is not known yet changes nothing", () => {
  for (const [text, news] of SENT) expect(readNews(answer(text.replace("{", '{"new":{"a":[1]},')))).toEqual(news);
});

it.each([
  ["no header", undefined], ["an empty one", ""], ["broken JSON", '{"account":null'], ["no object", "null"], ["a number", "7"], ["a list", "[null]"], ["a text", '"account"'],
  ["no account, which does not say that nobody is signed in", '{"version":"a"}'], ["no version", '{"account":null}'],
  ["an account that is no text", '{"account":0,"version":"a"}'], ["a version that is no text", '{"account":null,"version":1}'],
])("%s is no news", (_, text) => {
  expect(readNews(answer(text))).toBeUndefined();
});
