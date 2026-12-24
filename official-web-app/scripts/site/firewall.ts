// The limits on requests that are set at Vercel's firewall for the official site, so that one visitor cannot use up what is meant for all. They are
// written here as Vercel's interface writes them. Nothing here sets them: docs/official-site.md says where that is done, and how to undo it.
import type { Api } from "./tools.ts";

export type Condition = { type: string; op: string; key?: string; value?: string | string[]; neg?: boolean };
export type Rule = {
  name: string;
  conditionGroup: { conditions: Condition[] }[]; // it holds when all conditions of one group do
  action: { mitigate: { action: string; rateLimit?: { algo: string; window: number; limit: number; keys: string[]; action?: string | null } | null } };
};

export const WINDOW = 600; // seconds
export const MOST = 120; // requests of one address in that time
const VISITS = 10; // first visits from one address that must fit into it

/** How often one address may ask for the reader's files. */
export const READER_FILES: Rule = {
  name: "Reader files",
  conditionGroup: [{ conditions: [{ type: "path", op: "pre", value: "/reader/" }] }],
  action: { mitigate: { action: "rate_limit", rateLimit: { algo: "fixed_window", window: WINDOW, limit: MOST, keys: ["ip"], action: "rate_limit" } } },
};

/** How large a request's body may be: below 10,000 bytes, below 100,000 for what a player reports or suggests, which may have 60,000
 * (app/feedback/route.ts), and below 3,000,000 for the picture of a problem, which may have 2,600,000 (shared/feedback.ts). A request that can have a body must say how long it is. */
export const BODIES: Rule = {
  name: "Bodies",
  conditionGroup: [
    { conditions: [{ type: "path", op: "neq", value: "/feedback" }, { type: "path", op: "neq", value: "/feedback/picture" }, { type: "header", key: "content-length", op: "re", value: "^[0-9]{5,}$" }] },
    { conditions: [{ type: "path", op: "neq", value: "/feedback/picture" }, { type: "header", key: "content-length", op: "re", value: "^[0-9]{6,}$" }] },
    { conditions: [{ type: "header", key: "content-length", op: "re", value: "^([3-9][0-9]{6}|[0-9]{8,})$" }] },
    { conditions: [{ type: "method", op: "ninc", value: ["GET", "HEAD"] }, { type: "header", key: "content-length", op: "nex" }] },
  ],
  action: { mitigate: { action: "deny" } },
};

/** A sentence when the reader has so many files that the rule on them no longer fits. */
export const tooManyFiles = (count: number): string | undefined =>
  count * VISITS > MOST
    ? `The reader has ${count} files, and the firewall's rule "${READER_FILES.name}" lets one address ask for ${MOST} in ${WINDOW / 60} minutes. That is too few for ${VISITS} first visits: raise it at Vercel and in scripts/site/firewall.ts.`
    : undefined;

const OPPOSITE: Record<string, string> = { eq: "neq", inc: "ninc", ex: "nex" };
/** What a rule does, in one text, however Vercel writes it: a condition can be turned round by its operator or by `neg`. */
function inOneText({ conditionGroup, action: { mitigate: { action, rateLimit } } }: Rule): string {
  const groups = conditionGroup.map(({ conditions }) => conditions.map(({ type, op, key, value, neg }) => {
    const turned = neg ? OPPOSITE[op] ?? `not ${op}` : op;
    return JSON.stringify([type, turned, key?.toLowerCase(), Array.isArray(value) ? [...value].sort() : value]);
  }).sort()).map((conditions) => conditions.join()).sort();
  const limit = action === "rate_limit" && rateLimit ? [rateLimit.algo, rateLimit.window, rateLimit.limit, rateLimit.keys, rateLimit.action ?? "rate_limit"] : null;
  return JSON.stringify([groups, action, limit]);
}

type Config = { configured?: boolean; firewallEnabled?: boolean; rules?: (Rule & { active?: boolean; valid?: boolean })[]; managedRules?: { bot_protection?: { active?: boolean } } };

const UNSEEN = "Whether Vercel's firewall holds the site's rules could not be seen.";
const WHERE = "docs/official-site.md says how to set it.";

/** Asks Vercel for the firewall's settings, and gives a sentence for each one that is missing, switched off or different. It never throws, and shows nothing of the
 * answer: whether a version can go online does not depend on it. */
export function whatIsUnguarded(api: Api, project: string): string[] {
  try {
    const { configured, firewallEnabled, rules = configured === false ? [] : undefined, managedRules } = api(`/v1/security/firewall/config/active?projectId=${project}`) as Config;
    if (firewallEnabled === false) return ["Vercel's firewall is switched off."];
    if (!Array.isArray(rules)) return [UNSEEN];
    const sentences = [READER_FILES, BODIES].flatMap((rule) => {
      const there = rules.find(({ name }) => name === rule.name);
      if (!there) return [`The firewall's rule "${rule.name}" is missing at Vercel. ${WHERE}`];
      if (!there.active) return [`The firewall's rule "${rule.name}" is switched off at Vercel. ${WHERE}`];
      if (there.valid === false) return [`Vercel says that the firewall's rule "${rule.name}" is not valid. ${WHERE}`];
      return inOneText(there) === inOneText(rule) ? [] : [`The firewall's rule "${rule.name}" at Vercel is another than the one in scripts/site/firewall.ts. ${WHERE}`];
    });
    // "Log" and "Challenge" both count as switched on.
    return managedRules?.bot_protection?.active ? sentences : [...sentences, `Bot Protection is switched off at Vercel. ${WHERE}`];
  } catch {
    return [UNSEEN];
  }
}
