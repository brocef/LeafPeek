# Other applications use LeafPeek's core to read the game, without writing a plugin

The owner, on 2 January 2027: "We also should formally support people who want to use our core analyzer but not write a plugin. For example, there are lots of services and websites these days that are XP trackers and market scrapers, and they all do the same thing, which is read state from the game screen. And those people are likely not going to want to write a plugin, but rather use our core analysis engine so that they don't have to keep supporting their own version of it. This use case should be supported fully, and we should have examples on how you can use our core game analyzer with an existing application."

## What should change

- **Somebody with an application of their own adds LeafPeek's core as a package,** gives it pictures or lets it ask for the game's window, and gets what is known of the game and what happens in it. No plugin, no LeafPeek page, no look of LeafPeek's.
- **They get the same as a plugin gets:** the same `game`, the same events, the same promises on versions. So nothing has to be learned twice, and LeafPeek's own plugins show that it is enough.
- **Examples that run,** each small and each tested: an EXP tracker in a plain web page; the same in a page built with a framework; a list of shop prices that is handed to the application's own server; and how an application that has its own reader today changes over, value by value.
- **The README names both ways at once:** write a plugin, or use the core in your own application.
- **It is fully supported:** described, tested as a package in an empty project, with a version number whose meaning is written down.

## How it is today

- `@leafpeek/web/reader` reads the game in any web page, and `docs/for-developers.md` tells of it. It brings plugins, pages and storage along, and is not published.
- `leafpeek host-process`, for programs in any language and for servers, is to be taken out: since 29 December 2026 LeafPeek runs in the browser alone for players.
- `examples/` has plugins only.

## To settle in the spec

- **Which applications.** A web page is clear. Programs on a computer, such as trackers in Python or C#, and servers that get pictures are not: the decision of 29 December would leave them without a way. The owner is asked.
- **The cut of the packages:** the core alone (reading and the state), without plugins, pages and React. How large it is then.
- **What goes to npm and when.** The owner publishes; the name `@leafpeek` is being reserved.
- **Names of other players.** An application gets them, unlike a plugin from a file. The documents say what that asks of whoever builds it.
- **What the game's data ask for:** the credit for names and tables that come along.

## References

- leafpeek.work/2027-01-02-leafpeek-keeps-what-it-knows-of-the-game-and-the-debugger-shows-that-in-place-of-what-the-newest-picture: the interface is designed there, for plugins and applications alike
- `docs/for-developers.md`

## Added 2027-01-02: programs outside the browser too

The owner: "Yes, desktop applications or apps written in other languages should be able to use the core. The requirement for it to run in the browser was just for the official web app, not for all apps in general."

- **Programs in any language are a full use of the core,** beside web pages: on a player's computer, and on a server that gets pictures.
- **One way for all languages:** a program of LeafPeek's that takes pictures and answers with what is known and what happened, without plugins and pages. The spec compares it with a library that is linked in, and says whether `leafpeek host-process` becomes this or is replaced.
- **Who takes the pictures** is settled there as well: the application, or LeafPeek for it.
- **It is given out ready to use,** since nobody wants to build Rust for it: for which systems, how it is signed, and how large it is.
- **An example in Python and one in C#,** both tested as far as the build allows.

## Added 2027-01-02: the name on npm

The owner has reserved `@leafpeek` on npm, as an organization. Nothing is published there. Each publication is done by the owner.
