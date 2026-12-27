// What the site and the documents say of what is sent, now that a party gets a name and numbers: no old sentence is left, and the numbers are those of the code.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { PARTY } from "../../shared/party.ts";

const read = (path: string) => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8").replace(/&apos;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ");

describe("each place that said that nothing is sent names the party", () => {
  it.each<[string, RegExp[], RegExp[]]>([
    ["app/privacy/shared.tsx", [/unless you report a problem or join a party\. With a party go the name that you choose for it and how many of the quest's items you hold/, /In a party that includes the other members' names and numbers/], [/unless you report a problem\./]],
    ["app/privacy/official.tsx", [/No other player can, but for your party\./, /every 15 seconds to a minute while you are in a party/, /How often \{PARTY_ASKED\}/, /\{PARTY_ASKED_GOES\}/, /\{PARTY_ITSELF\}/, /\{PARTY_TAKES\}/, /\{PARTY_GOES\}/, /"Leave the party"/], [/No other player can\.</, /whether you are still signed in\. So the logs/]],
    ["app/privacy/Copy.tsx", [/\{PARTY_TAKES\}/, /\{PARTY_GOES\}/, /\{PARTY_ITSELF\}/, /counts how often<\/b> \{PARTY_ASKED\}/, /\{PARTY_ASKED_GOES\}/], []],
    ["app/(player)/sharing-words.ts", [/unless you report a problem or join a party\./], [/unless you report a problem\. /]],
    ["README.md", [/one picture if they add it, and what a party gets/], [/and one picture if they add it\. Settings/]],
    ["docs/design.md", [/in a party a name and how many of the quest's items a player holds/], [/and one picture if they add it \("Feedback"\)\. /]],
    ["../README.md", [/If you join a party there, the party gets the name you choose and how many of the quest's items you hold/, /your reports, and your party while it goes on/], [/your sign-ins and your reports\. The companies/]],
    ["../docs/privacy.md", [/If you join a party there/, /its members see the name you chose/, /Nothing that is read is sent,\*\* but what a party gets/, /the overlay also gets the members' names/, /How often your page asked for a party today/, /one question to `\/party`/], [/Nothing that is read is sent,\*\* but the details/]],
    ["../docs/design.md", [/What a page hands a plugin/], []],
  ])("%s", (path, there, gone) => {
    const text = read(path);
    for (const sentence of there) expect(text, String(sentence)).toMatch(sentence);
    for (const sentence of gone) expect(text, String(sentence)).not.toMatch(sentence);
  });
});

it("the numbers in the texts are those of the code", () => {
  const [shared, official, design, operator, plugins] = ["app/privacy/shared.tsx", "app/privacy/official.tsx", "docs/design.md", "docs/official-site.md", "../docs/bundled-plugins.md"].map(read) as [string, string, string, string, string];
  expect(shared).toContain(`after ${PARTY.minutes} minutes at the latest`);
  expect(shared).toContain(`for ${PARTY.silent} minutes you are out`);
  expect(official).toContain(`up to ${PARTY.members} players`);
  expect(design).toContain(`${PARTY.site.toLocaleString("en")} requests in ${PARTY.days} days for all, ${PARTY.accountADay.toLocaleString("en")} a day for an account`);
  expect(design).toContain(`From ${PARTY.noNew.toLocaleString("en")} on no party is made`);
  expect(design).toContain(`gives up after ${PARTY.time / 1000} seconds`);
  expect(operator).toContain(`values ((now() at time zone 'utc')::date, ${PARTY.site})`);
  expect(plugins).toContain(`up to ${PARTY.members} players see each other's numbers`);
});
