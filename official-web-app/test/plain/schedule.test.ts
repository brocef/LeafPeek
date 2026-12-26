// Vercel asks once an hour for the address that deletes old pictures and has the operator told of new reports (app/health/route.ts). Nothing else would, at the official site.
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { PICTURES } from "../../shared/feedback.ts";

it("the schedule asks for /health every hour, with a GET, and two days without it are still within the 28 that the Privacy Policy names", () => {
  const { schedules } = JSON.parse(readFileSync(new URL("../../vercel.json", import.meta.url), "utf8"));
  expect(schedules).toEqual({ hourly: { schedule: expect.stringMatching(/^[1-5]?\d \* \* \* \*$/), path: "/health", requestMethod: "GET" } }); // without the method Vercel sends a POST, which is answered 405
  expect(readFileSync(new URL("../../app/health/route.ts", import.meta.url), "utf8")).toMatch(/export async function GET\(/);
  expect(PICTURES.days + 3).toBe(28); // two days without a look, and one to spare
  for (const path of ["app/privacy/official.tsx", "app/(player)/report-picture-words.ts", "../docs/privacy.md"]) expect(readFileSync(new URL(`../../${path}`, import.meta.url), "utf8"), path).toMatch(/after\s+28 days at the (most|latest)/);
});
