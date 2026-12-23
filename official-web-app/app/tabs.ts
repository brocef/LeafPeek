/** Tells this browser's other tabs for whom the server has drawn this page, and hears the same from each that opens later. Gives what ends it.
 * @param account the mark of the account (shared/mark.ts), or null when nobody is signed in
 * @param differs is called when another tab was drawn for somebody else. By then that may be over: it is a reason to ask the server, and no answer. */
export function tellTabs(account: string | null, differs: () => void): () => void {
  const tabs = new BroadcastChannel("leafpeek-account");
  tabs.onmessage = ({ data }) => { if (data !== account) differs(); };
  tabs.postMessage(account);
  return () => tabs.close();
}
