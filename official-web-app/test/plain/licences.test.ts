// The page of the licences names what is really given out: the texts of the packages in the pages' scripts, and FFmpeg as the reader's own list has it.
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { FFMPEG, OPENCV } from "../../app/licences/ffmpeg.ts";
import { WEB } from "../../app/licences/web.ts";

const read = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");

it.each([["React", ["react", "react-dom", "scheduler"], "LICENSE"], ["Next.js", ["next"], "license.md"]])("the text of %s is that of the installed packages", (name, packages, file) => {
  const { text } = WEB.find((one) => one.name === name)!;
  for (const one of packages) expect(text.trim(), one).toBe(read(`../../node_modules/${one}/${file}`).replaceAll("\r\n", "\n").trim());
});

it("the pages name every package whose text they need", () => {
  expect(WEB.map(({ name }) => name)).toEqual(["React", "Next.js"]);
});

it("FFmpeg's version, its source and the two recipes are those of the reader's list", () => {
  const { packages } = JSON.parse(read("../../../tools/reader-packages.json")) as { packages: { name: string; version: string; licence: string; source: string; recipe?: string }[] };
  const of = (name: string) => packages.find((one) => one.name === name)!;
  const { version, licence, source, recipe } = of("FFmpeg");
  expect({ ...FFMPEG, licence }).toEqual({ version, licence: "LGPL-2.1-or-later", source, recipe });
  expect(OPENCV).toEqual({ source: of("opencv-python").source, recipe: of("opencv-python").recipe });
});
