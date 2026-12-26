import { Contact } from "../Contact.tsx";
import { Card } from "../TextPage.tsx";

// What is said here must be true for the code that goes online with it, and for how the site is run (docs/design.md, "The terms of use").
// Whoever changes this text in something that matters sets the day too.
const CHANGED = "26 December 2026";

type Given = { contact: string | undefined };

/** The terms of the official site. */
const Official = ({ contact }: Given) => (
  <>
    <p>LeafPeek is a small hobby project, and this site is free. These are the rules for using it. Its makers wrote them, not a lawyer. Last changed: {CHANGED}.</p>
    <Card title="This site is for people">
      <p>Use it yourself, by hand, in a web browser. By signing in you agree to these terms.</p>
    </Card>
    <Card title="No bots, scripts or scraping">
      <ul>
        <li><b>Do not let a program use this site for you:</b> no bots, no scrapers or crawlers, no scripts that sign in, click, or ask our addresses for data, and no collecting of its pages or files by a
          program. This also holds for AI assistants and agents that act on their own.</li>
        <li><b>What LeafPeek&apos;s own pages do by themselves</b> while you have them open is fine. So are the ordinary helps of a browser, such as a screen reader, a password manager or a translation.</li>
        <li><b>Whoever wants to do otherwise</b> asks us first: <Contact contact={contact} />.</li>
      </ul>
    </Card>
    <Card title="There is no interface for other programs">
      <ul>
        <li><b>We offer no API.</b> The addresses that our pages use are for our pages alone. They can change or go at any time, without a word.</li>
        <li><b>If you want to build on LeafPeek,</b> take its source code and run it on your own computer or server: <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>. Its licence
          says what you may do with it. These terms are about this site, and take nothing away from that licence.</li>
      </ul>
    </Card>
    <Card title="What we do about it">
      <p>For some of what this site gives out, we limit how often one internet address may ask. We may block an address, or close an account, that breaks these rules.</p>
    </Card>
    <Card title="No promises">
      <p>The site can be slow, wrong, away or gone for good. We give no guarantee for it.</p>
    </Card>
    <Card title="Questions">
      <p>Write to <Contact contact={contact} />.</p>
      <p>When these terms change in something that matters, the day at the top changes. Earlier versions are in <a href="https://github.com/brocef/LeafPeek">LeafPeek&apos;s public repository</a>.</p>
    </Card>
  </>
);

/** What stands there on a copy that somebody else runs: its rules are not ours to set. */
const Copy = ({ contact }: Given) => (
  <p>This copy of LeafPeek is not run by LeafPeek&apos;s makers. Whoever runs it sets the rules for using it. To learn them, ask <Contact contact={contact} />.</p>
);

/** The rules for using this site. */
export const Terms = ({ official, contact }: Given & { official: boolean }) => (official ? <Official contact={contact} /> : <Copy contact={contact} />);
