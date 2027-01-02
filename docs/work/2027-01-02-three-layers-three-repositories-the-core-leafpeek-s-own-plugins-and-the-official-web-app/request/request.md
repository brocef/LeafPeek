# Three layers, three repositories: the core, LeafPeek's own plugins and the official web app

The owner, on 2 January 2027: "I'm thinking it might make sense to even make it entirely new detached repository for the official web app and also for maybe the plugins as well. The core repo really should offer just the core analysis engine and game state knowledge and make it available to other applications."

And: "I see 3 different layers here. We have the core part, which is written in Rust and is used by applications either as a binary or as compiled to WASM. The second layer is the plugin layer, and that is really just the plugins we've made ourselves. The plugins should be written in TypeScript, and that is the official and recommended way to write and execute plugins, but obviously people could do so with other languages if they wanted. And the third layer is the official LeafPeak web application, which we host, but other people are able to host as well."

## The layers

1. **The core:** reading pictures and knowing the game's state. In Rust, used as a program or as WebAssembly, by any application.
2. **LeafPeek's own plugins:** in TypeScript, the recommended way. Other languages stay possible.
3. **The official web app:** hosted by us, and by others who want to.

Each layer uses only what the one below it publishes.

## When

The layers hold from now on, as a rule for every design. The repositories are parted later: the owner said "might" and "maybe", so the step itself needs his yes. What it waits for:

- the new interface of the core, since until then a change often goes through several layers;
- the plugins as projects of their own, and nothing in the core that knows them;
- packages on npm, published by the owner, since the other repositories then get the core from there.

## How closely they hang together today (main, 2 January 2027)

Of 2,172 commits since 25 December 2026, merges left out:

- 107 touch the official web app, 30 of them also `rust/`, `web/` or `leafpeek/`;
- 65 touch the plugins' sources, 32 of them also the core's folders.

The web app uses `@leafpeek/web` by a path in this repository, and 17 of its scripts and tests name folders above its own (a search for such paths; each is to be looked at). 67 files in `rust/` name a plugin of LeafPeek's or its built files.

## To settle in the spec

- **Where the parts between the layers go:** what runs plugins, the plugin kit, the overlay, and the web library with its pages. Proposed: they stay with the core as packages of their own, and the core can be used without them.
- **How a change that needs two repositories is tried** before anything is published: a local package file, as the owner's rule for publishing says.
- **Which versions fit together,** and how the web app says so.
- **Whether the history goes along,** and where work items, taxonomy and capabilities go.
- **The tests that cross layers,** such as the web app's in a browser with the real reader.
- **Whether the web app's repository is public.**

## Decided 2027-01-02: one repository of several projects

The owner: "Yeah, I'm fine with keeping a single repository for now. I don't see a compelling reason to split them up into other repositories. But we can treat the project repository as a monorepo of multiple semi-independent projects."

So nothing is parted, and what stands above under "When" and "To settle in the spec" about separate repositories no longer holds. This item is now about the projects inside the one repository:

- **The core, each of LeafPeek's own plugins, and the official web app are projects of their own,** each with its README, its tests and its list of what it uses. So are the parts between them: what runs plugins, the plugin kit, the overlay, and the web library.
- **A project uses another only as a package,** by what it offers, never by a path into its folder. A test holds that. The direction is web app, plugins, core, and never back.
- **Each can be built and tested alone.** A change in a plugin does not need the core's tests, and the other way round where the interface stays the same.
- **Existing paths across the border** are listed and taken away one by one: 17 files of the web app, and Rust's tests that read the plugins' books and built files.

It no longer waits for packages on npm.
