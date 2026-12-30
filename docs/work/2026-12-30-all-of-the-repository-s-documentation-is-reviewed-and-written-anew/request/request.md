# All of the repository's documentation is reviewed and written anew

The owner, 30 December 2026: "Create a work item that follows all of the other ones which is a complete review and rewrite of the repo's documentation. We will probably make updates to the docs while working on each task, but I want to do a final sweep at the very end."

## Why

Each task keeps the documents true for what it changes. None of them asks whether the whole is still well told. The documents have grown since the beginning of December, through a Python version, a rewrite in Rust, and the move to the browser. `docs/design.md` alone has over 4,700 lines, `docs/plugins.md` over 1,600 and `docs/displays.md` over 1,200, much of it the history of decisions.

## Wanted

1. **Every document is read against the finished code**, each statement, command, path, setting and example. What is wrong is corrected, and what is no longer true or needed goes.
2. **The documents are written anew from their readers' side,** and not mended line by line:
   - a player: what LeafPeek is, how it is used in the browser, what the overlay is for, what is private
   - somebody who writes a plugin: the kit, from the first example to a finished plugin, in TypeScript and in plain JavaScript
   - somebody who works on LeafPeek itself, or runs their own server: how it is built, tested and changed
   - coding agents: AGENTS.md
3. **Each fact stands in one place,** and others link to it.
4. **What holds now is apart from how it came to be.** Decisions with their reasons stay findable, but nobody has to read them to learn how something works.
5. Plain language, short sections, no walls of text. Pictures show the finished look, with every name and all chat under black.

## What belongs to it

README.md, CONTRIBUTING.md, AGENTS.md, all of `docs/` outside the work items, the taxonomy and the capability records, `guides/`, the READMEs in the packages, examples and the web app's own documents, and the comments of the kit that a plugin's author reads.

It leaves alone: the work items' own records, the release notes of released versions, and the lawyer's texts (Terms and Privacy Policy). A change of AGENTS.md or of the agents' files needs the owner's yes.

## When

Last, after every other part of the item that holds it. Until then each task goes on updating the documents that it touches.

## Done when

- Somebody who does not know LeafPeek follows each path (play, write a plugin, build it) by the documents alone, and gets there. An agent with a fresh view tries it, on a Mac and on Windows.
- Every command, link and example was run or opened.
- The owner has read the README and the guide for plugin authors.
