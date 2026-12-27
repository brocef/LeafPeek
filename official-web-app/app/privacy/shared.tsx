import type { Given } from "../Agreement.tsx";

// What the Privacy Policy of the official site and that of a copy have in common. It must be true for the code that goes online with it.
export const NOTHING_SENT = <li><b>Your browser reads the game itself.</b> No picture of the game is sent to this site, unless you add one to a problem report. Nothing that is read from it is sent either, unless you report a problem or join a party.
  With a party go the name that you choose for it and how many of the quest&apos;s items you hold.</li>;

/** What a party takes, in the words of both. */
export const PARTY_TAKES = <>the name you chose for it, whether you made it, when you joined, when your page last asked, and for each of the quest&apos;s three items how many you hold, when that was read or typed, which of the two, and
  whether it can be more</>;
/** What is kept of the party beside its members. */
export const PARTY_ITSELF = <>the party&apos;s code, when the party was made, and whether joining is still open</>;
export const PARTY_GOES = <>you leave the party, or about an hour after it has ended, which it does after 90 minutes at the latest. Without word of your page for 15 minutes you are out, and it goes in the same way. If the site stands still for longer, it goes as soon as the site
  runs again. What is kept of the party itself goes with its last member</>;
/** What is counted, as it follows "how often". */
export const PARTY_ASKED = <>your page has asked for a party today: when you start reading the game, to see whether you are in one, for as long as you are in one, and when you make, join, close or leave one or press &quot;Stop sharing&quot;</>;
export const PARTY_ASKED_GOES = <>the day is over (UTC), and about an hour more, or your account is deleted. If the site stands still for longer, it goes as soon as the site runs again</>;

/** What lies in the player's own browser: the same on every copy of the app. */
export const InYourBrowser = ({ dataHere }: Pick<Given, "dataHere">) => (
  <>
    <ul>
      <li><b>Cookies</b> whose names begin with <code>__Host-leafpeek</code>. They keep you signed in, and serve nothing else. They hold the facts about your account that this page names, and the passes that
        keep you signed in. No script can read them. They go from this browser when you sign out, or about 400 days after your last visit. You stay signed in for about 400 days at
        most. One cookie stays after you sign out, with a random number that names nobody. It says which sign-in in this browser is the newest, and goes about 400 days after it. If you press
        &quot;Sign in&quot; and then cancel at Discord, the cookies of that attempt stay for up to 400 days, or until you sign in.</li>
      <li><b>What LeafPeek keeps for you:</b> your settings, the shops that you looked at, with prices and the names of their sellers, and your sessions. It stays on your computer when you sign out, until you
        or the browser delete it. We get none of it, except the details that go with a problem you report.</li>
      <li><b>Whoever uses the same browser on your computer can read it,</b> also when you are signed out.</li>
      <li><b>For each player who used LeafPeek here,</b> a mark that it keeps something, so that it can tell you when the browser has deleted it.</li>
      <li><b>For each player who has chosen it here,</b> how long LeafPeek waits before it takes a picture for a problem report, and whether it plays a sound then.</li>
      <li><b>If you use LeafPeek&apos;s overlay on the game,</b> a key by which this browser and the overlay on your computer know each other. We never get it. What the overlay draws goes to it from your
        browser, on your computer, and not over the internet. In a party that includes the other members&apos; names and numbers.</li>
      <li><b>A log that you save</b> is a file on your computer. It can hold names from the game. Look at it before you give it to somebody.</li>
    </ul>
    {dataHere}
    <noscript><p>To see here what is kept, and to delete it, switch JavaScript on. Your browser&apos;s settings can delete the data of this site too.</p></noscript>
  </>
);

