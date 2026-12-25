// A picture of the game leaves the browser in one way alone: one file asks the reader for it, and one sends it.
import { readdirSync, readFileSync } from "node:fs";
import { expect, it } from "vitest";

const APP = new URL("../../", import.meta.url);
const files = ["app", "shared"].flatMap((folder) => readdirSync(new URL(folder, APP), { recursive: true, encoding: "utf8" }).filter((name) => /\.tsx?$/.test(name)).map((name) => `${folder}/${name.replaceAll("\\", "/")}`)).sort();
/** Without comments, which may speak of it. */
const code = (path: string) => readFileSync(new URL(path, APP), "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|\s)\/\/.*/g, "");
const naming = (word: RegExp) => files.filter((path) => word.test(code(path)));

it("the reader is asked by the sharing alone, for the report's picture alone", () => {
  expect(naming(/\.takePicture\b/)).toEqual(["app/(player)/report-picture.ts", "app/(player)/sharing.ts"]);
  expect(naming(/\bsharing\.picture\b/)).toEqual(["app/(player)/Shell.tsx"]);
  expect(naming(/new ReportPicture\(/)).toEqual(["app/(player)/Shell.tsx", "app/(player)/send-feedback.ts"]); // the second gives a problem without a share none
});

it("the page sends it from one file, to one address, which the server's guard knows", () => {
  expect(naming(/["'`]\/feedback\/picture["'`]/)).toEqual(["app/(player)/send-feedback.ts", "app/only-ours.ts"]);
  expect(naming(/image\/png/)).toEqual(["app/(player)/report-picture.ts", "app/(player)/send-feedback.ts", "app/feedback/picture/route.ts", "shared/reader-files.ts"]); // the last names the types of the reader's own files
});

it("its pixels are touched by the part of the page that shows it, and nothing else makes a file of any", () => {
  expect(naming(/\bnearlyWhole\b/)).toEqual(["app/(player)/report-picture.ts"]);
  expect(naming(/\bpixelsOf\b/)).toEqual(["app/(player)/ReportPicture.tsx", "app/(player)/report-picture.ts"]);
  expect(naming(/\b(toBlob|toDataURL|convertToBlob|createObjectURL|getImageData|sendBeacon)\b/)).toEqual(["app/(player)/SaveLog.tsx", "app/(player)/report-picture.ts"]);
});
