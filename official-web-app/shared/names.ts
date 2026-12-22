// Which names one may sign in with, where one signs in with a name alone (only in local development).

/** What the page says of a name that is none. */
export const NAME_RULE = "A name is 1 to 20 of the letters a to z, digits, - and _.";

/** What was typed as a name: without the spaces around it, and in small letters, so that "Alex" is "alex". Undefined when it is none.
 * It is looked at before its letters are made small: a few letters of other alphabets become one of a to z then. */
export function nameFrom(typed: string | null): string | undefined {
  const name = typed?.trim() ?? "";
  return /^[A-Za-z0-9_-]{1,20}$/.test(name) ? name.toLowerCase() : undefined;
}
