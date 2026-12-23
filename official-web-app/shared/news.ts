// The news: what an answer of the server tells an open page beside what it was asked for. It is a header, so that any answer can hold it, and
// each request of a page brings it along. During an update a page is of the version before, or the one before that. So a field never changes
// its meaning, new ones are only added, and a page passes over what it does not know. test/plain/news.test.ts holds the header word for word.

const NAME = "leafpeek-news";

export type News = {
  /** The mark (mark.ts) of the account that the request's cookie is of, or null when nobody is signed in. */
  account: string | null;
  /** The app's version (version.ts). */
  version: string;
};

export const newsHeader = ({ account, version }: News): Record<string, string> => ({ [NAME]: JSON.stringify({ account, version }) });

/** The news in this answer. There is none while the database is away, nor when another program than ours answers, as the proxy does for a server that is down:
 * so none does not mean that nobody is signed in. */
export function readNews({ headers }: { headers: Headers }): News | undefined {
  let read: Partial<Record<string, unknown>> | null;
  try {
    read = JSON.parse(headers.get(NAME) ?? "");
  } catch {
    return undefined;
  }
  const { account, version } = read ?? {};
  return (typeof account === "string" || account === null) && typeof version === "string" ? { account, version } : undefined;
}
