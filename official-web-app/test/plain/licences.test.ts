// The page of the licences names what is really given out: the texts of the packages in the pages' scripts, and FFmpeg as the reader's own list has it.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { FFMPEG, OPENCV } from "../../app/licences/ffmpeg.ts";
import { WEB } from "../../app/licences/web.ts";

const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");

const NEXT = "next/dist/compiled";
it.each([
  ["React", ["react", "react-dom", "scheduler", ...["react", "react-dom", "scheduler", "react-server-dom-turbopack"].map((name) => `${NEXT}/${name}`)], "LICENSE"],
  ["Next.js", ["next"], "license.md"],
  ["SWC's helpers", ["@swc/helpers"], "LICENSE"],
  ["process", [`${NEXT}/process`], "LICENSE"],
])("the text of %s is that of the installed packages", (name, packages, file) => {
  const { text } = WEB.find((one) => one.name === name)!;
  for (const one of packages) expect(text.trim(), one).toBe(read(`../../node_modules/${one}/${file}`).replaceAll("\r\n", "\n").trim());
});

/** The packages that Next.js's file for older browsers is made of. No text of theirs is installed. */
const FOR_OLDER = { "core-js": "Denis Pushkarev", "whatwg-fetch": "GitHub, Inc.", "object-assign": "Sindre Sorhus" };
const LOOK = "Next.js's file for older browsers has changed. Look at packages/next-polyfill-nomodule/package.json in Next.js's source at the installed version, bring the texts of the versions "
  + "named there into app/licences/web.ts, and change this test.";

it("the texts of what Next.js's file for older browsers holds are for the versions in it", () => {
  const file = readFileSync(new URL("../../node_modules/next/dist/build/polyfills/polyfill-nomodule.js", import.meta.url));
  const of = (name: string) => WEB.find((one) => one.name === name)!;
  expect(file.toString("utf8").match(/version:"([^"]+)",mode:"[^"]*",copyright:"[^"]*Denis Pushkarev/)?.[1], LOOK).toBe(of("core-js").version);
  // The other two do not say their version in the file, so it must be the very file that was looked at.
  expect(createHash("sha256").update(file).digest("hex"), LOOK).toBe("0973c1d64c88adc8e3c950410cb58b288f72118d5965b78049438deb8f2f9683");
  for (const [name, holder] of Object.entries(FOR_OLDER)) {
    expect(of(name).version, name).toMatch(/^\d+\.\d+\.\d+$/);
    expect(of(name).text, name).toMatch(new RegExp(`Copyright \\(c\\) .*${holder}`));
  }
});

it("the page names nothing more and nothing less than what was found in the scripts", () => {
  expect(WEB.map(({ name }) => name)).toEqual(["React", "Next.js", "SWC's helpers", "process", ...Object.keys(FOR_OLDER), "GitHub's mark, from Octicons"]);
});

it("FFmpeg's version, its source and the two recipes are those of the reader's list", () => {
  const { packages } = JSON.parse(read("../../../tools/reader-packages.json")) as { packages: { name: string; version: string; licence: string; source: string; recipe?: string }[] };
  const of = (name: string) => packages.find((one) => one.name === name)!;
  const { version, licence, source, recipe } = of("FFmpeg");
  expect({ ...FFMPEG, licence }).toEqual({ version, licence: "LGPL-2.1-or-later", source, recipe });
  expect(OPENCV).toEqual({ source: of("opencv-python").source, recipe: of("opencv-python").recipe });
});
