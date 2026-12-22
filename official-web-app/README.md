# The official LeafPeek web app

This is LeafPeek's own site: a web app that players sign in to with Discord, to use LeafPeek in their browser with nothing installed.
**It is no part of the LeafPeek library**, and nothing in the library uses it.

- **To use it:** open the official site. It has no address yet.
- **To host it, or to run it on your own computer:** you may do both; read on.
- **To build a tool of your own, use the library** and not this code: [LeafPeek's README](../README.md) says how to begin, and
  [docs/displays.md](../docs/displays.md) how to show plugins in a web app of your own. This app can change at any time without a word to those
  who build on it.

So far a player can sign in and out, and nothing more.

## Run it on your own computer

**Do not open it to the internet yet.** It has no limit on requests: a stranger could fill its database, and make it ask Discord so often that
Discord refuses it.

You need [git](https://git-scm.com/), Node 24.12 or a later 24, Postgres 17 or newer, and Chrome.

1. Get the repository, install the library's own packages, and then the app's:

   ```sh
   git clone https://github.com/brocef/LeafPeek.git
   cd LeafPeek
   npm ci --ignore-scripts
   cd official-web-app
   npm run library
   ```

   The last command builds the library and installs the app's packages, with a copy of the library among them.
2. Make an empty database, once: `createdb leafpeek`.
3. In [Discord's developer portal](https://discord.com/developers/applications), make an application and add the redirect
   `http://localhost:3000/api/auth/callback/discord`.
4. Copy `.env.example` to `.env`, and fill in its three settings. Git ignores `.env`.
5. Run `npm run dev`, and open `http://localhost:3000` in Chrome.

If a setting is missing or wrong, the app does not start, and says which one and what to do.

## Host it for others

Not yet. A container, and steps for the person who runs it, come later, once the app limits requests.

## More

- [docs/design.md](docs/design.md): how the app is built, and why.
- [docs/development.md](docs/development.md): its commands and tests, and how it takes the library.
