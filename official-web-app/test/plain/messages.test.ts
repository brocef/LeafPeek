// What the session program writes to a page. A page that is open during an update is of the version before, so each message that a version
// ever sent stands here word for word: change none, only add. A line may go two versions after the server stopped sending it.
import { expect, it } from "vitest";
import { readMessage, writeMessage, type Message } from "../../shared/messages.ts";

const SENT: [string, Message][] = [
  ['{"type":"welcome","version":"0123456789ab","account":"Ab3_-6789012345678901x"}', { type: "welcome", version: "0123456789ab", account: "Ab3_-6789012345678901x" }],
];

it.each(SENT)("%s is written so, and read", (text, message) => {
  expect(writeMessage(message)).toBe(text);
  expect(readMessage(text)).toEqual(message);
});

it("a field that is not known yet changes nothing", () => {
  for (const [text, message] of SENT) expect(readMessage(text.replace("{", '{"new":{"a":[1]},'))).toMatchObject(message);
});

it.each([
  ["a type that is not known yet", '{"type":"later","version":"a","account":"b"}'],
  ["no type", '{"version":"a","account":"b"}'],
  ["a type that every object has", '{"type":"constructor"}'],
  ["an empty text", ""],
  ["broken JSON", '{"type":"welcome","version":"a"'],
  ["no object", "null"], ["a number", "7"], ["a list", '["welcome"]'], ["a text", '"welcome"'],
  ["a welcome without its version", '{"type":"welcome","account":"b"}'],
  ["a welcome without its account", '{"type":"welcome","version":"a"}'],
  ["a welcome whose version is no text", '{"type":"welcome","version":1,"account":"b"}'],
  ["bytes", new ArrayBuffer(2)], ["nothing", undefined],
])("%s is passed over", (_, data) => {
  expect(readMessage(data)).toBeUndefined();
});
