// GitHub's Dependabot proposes new versions of every package that the app runs on. What its entry leaves out gets no security
// proposal either.
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";

const read = (path: string) => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");

it("every package that the app runs on may be proposed", () => {
  const entry = read("../.github/dependabot.yml").split(/^  - (?=package-ecosystem:)/m).find((text) => /^package-ecosystem: npm\n +directory: \/official-web-app\n/.test(text))!;
  const allowed = [...entry.matchAll(/^ +- dependency-(name|type): (\S+)$/gm)].map(([, kind, value]) => `${kind} ${value}`);
  const packages = Object.entries<string>(JSON.parse(read("package.json")).dependencies).filter(([, version]) => !version.startsWith("file:")).map(([name]) => name);
  expect(packages).toContain("react");
  expect(packages.filter((name) => !allowed.includes("type production") && !allowed.includes(`name ${name}`))).toEqual([]);
});
