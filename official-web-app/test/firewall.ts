// Whether a rule of Vercel's firewall holds for a request, as its documentation describes the conditions (vercel.com/docs/vercel-firewall/vercel-waf/rule-configuration).
// It knows the ones that scripts/site/firewall.ts uses, and fails for any other.
import { BODIES, READER_FILES, type Condition, type Rule } from "../scripts/site/firewall.ts";

export type Asks = { method: string; path: string; headers?: Record<string, string | string[] | undefined> };

function holds({ type, op, key, value }: Condition, { method, path, headers = {} }: Asks): boolean {
  const known: Record<string, string | string[] | undefined> = { method, path: path.split("?")[0], header: headers[key ?? ""] };
  if (!(type in known)) throw new Error(`This knows no condition on ${type}.`);
  const text = known[type] as string | undefined;
  switch (op) {
    case "nex": return text === undefined;
    case "neq": return text !== value;
    case "ninc": return !value!.includes(text!);
    case "pre": return text !== undefined && text.startsWith(value as string);
    case "re": return text !== undefined && new RegExp(value as string).test(text);
    default: throw new Error(`This knows no operator ${op}.`);
  }
}

export const holdsFor = ({ conditionGroup }: Rule, asks: Asks): boolean => conditionGroup.some(({ conditions }) => conditions.every((condition) => holds(condition, asks)));

/** Vercel's answer about its firewall when all is set as it should be. */
export const allSet = () => structuredClone({
  firewallEnabled: true,
  rules: [READER_FILES, BODIES].map((rule) => ({ ...rule, id: `rule_${rule.name}`, active: true })),
  managedRules: { bot_protection: { active: true, action: "log" } },
});
