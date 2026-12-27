import { Contact } from "../Contact.tsx";
import { Card } from "../TextPage.tsx";
import { DataHere } from "./DataHere.tsx";
import { InYourBrowser, NOTHING_SENT, PARTY_GOES, PARTY_TAKES } from "./shared.tsx";

/** The Privacy Policy of a copy that somebody else runs, with other logs and backups, of which we know nothing. */
export const Copy = ({ contact }: { contact: string | undefined }) => (
  <>
    <p>This copy of LeafPeek is not run by LeafPeek&apos;s makers. Whoever runs it answers for it: {contact ? <Contact contact={contact} /> : "ask whoever gave you this address"}.</p>
    <ul>
      {NOTHING_SENT}
      <li><b>For your account it keeps</b> your Discord id, username, display name, the address of your picture, and when you signed in. It asks for no e-mail address. It also keeps what you
        send with &quot;Report a problem or suggest something&quot;: your words, and with a problem the details that the page shows you before, and a picture of the game, if you add one. The app deletes a picture
        after 28 days at the most, while the site runs. You can delete it earlier: Profile &gt; &quot;What you sent&quot; &gt; &quot;Delete the picture&quot;.</li>
      <li><b>If you make or join a party,</b> it keeps {PARTY_TAKES}, until {PARTY_GOES}. Your party sees the name and the numbers, and whoever has the party&apos;s code can come in until its maker closes joining. It also counts how often your page asks
        for a party on a day, once whenever you start reading the game and then while you are in one, until about an hour after that day.</li>
      <li><b>Ask whoever runs it</b> how long they keep logs and backups. Your account you delete yourself: Profile &gt; &quot;Delete my account&quot;.</li>
    </ul>
    <Card title="In your browser"><InYourBrowser dataHere={<DataHere />} /></Card>
  </>
);
