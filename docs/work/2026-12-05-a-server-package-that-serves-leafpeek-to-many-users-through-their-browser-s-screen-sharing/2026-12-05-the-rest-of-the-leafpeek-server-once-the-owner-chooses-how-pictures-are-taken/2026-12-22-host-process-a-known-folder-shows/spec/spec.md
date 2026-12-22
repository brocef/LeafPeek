# A known folder in encoded text, and in a plugin's panel

## Capability changes

`leafpeek.capabilities/host/process` changes: a player's logs and views name a known folder in more forms, and a plugin's panel is cleaned
too. No capability is added and no term changes.

## Problem

`leafpeek/host/hide.py` writes each folder that LeafPeek knows by its name (step 1). Each claim of the request was tried on bd6f43c7, with
the known folder `/data/accounts/17`. All are true.

| Text | Why the folder still shows |
| --- | --- |
| `?folder=%2Fdata%2Faccounts%2F17&v=1` | `AFTER` takes `17&v` for the name of another folder |
| `%22%2Fdata%2Faccounts%2F17` | the last letter of `%22` stands before the path, as if it were inside a word |
| `file%3A%2F%2F%2Fdata%2Faccounts%2F17` | the same, with `%3A` |
| `\u300c/data/accounts/17`, `\ufffd/data/…` | the same; in LeafPeek's own lines step 2 shortens it, in a plugin's nothing does |

Two more forms were found with them: an address encoded twice (`%252Fdata…`), and `?folder=/data/accounts/17&v=1` with plain slashes.

**The panel's error text does not pass through `hide.py`.** The plugin library writes it (`leafpeek/plugin.py:301-303`), the host checks it
(`Drawing.of`, called at `leafpeek/host/plugins.py:439`), and the view takes it as it is (`leafpeek/host/host.py:294`). Only the plugin's
`problem` is cleaned there (`host.py:293`). `docs/displays.md` says so under "Not hidden".

Nothing LeafPeek writes today is known to hold such an address. A plugin that makes web requests can.

## Goals

- A known folder is written by name in the forms above, in a plugin's lines and in LeafPeek's own.
- The texts of a plugin's panel are cleaned as the lines of its log are: known folders by name.
- The time stays in proportion to the text, whatever the text is.

## Non-goals

- Step 2, the shortening of other paths, does not look inside encoded text. It is no promise.
- A plugin's `data`, its shapes on the game's picture, and its page are not cleaned.
- Other codes, such as `&#x2F;` in HTML or base64.
- The patterns that find a folder in the text itself are not rewritten.

## Design

**One rule: also look at a decoded copy.** The same search that reads the text reads up to three copies of it:

1. the text with its percent codes decoded, up to three times over (`%2F`, `%252F`, `%25252F`);
2. the same, with the signs that divide an address as spaces (below), if the text has any;
3. the first copy with the backslash codes of JSON and Python decoded too (`\u300c`, `\x1b`). Codes of one letter (`\n`) stay: in JSON, `D:\\new` is
   a folder. The pattern for plain text knows them already.

Each letter of a copy knows where it stood in the text, so what is found is replaced in the text itself. Nothing else of the text changes.

**Why a copy, and not more patterns.** What stands before a path can be any sign in any code. A pattern has to list them; a copy shows the sign
itself, and the rule for plain text then says whether a path can start there. No name of a folder needs one more form.

**What counts in a copy.** Everything found there. The copy decides where a folder begins and ends: in `/data/17%20now` a space ends it, and
`/data/17%30` is the folder `170`. (Changed after review round 1: the text itself decided, and took `%20` for more of the name.)

**Signs that divide an address.** In the second copy, a plain `&`, `+`, `#`, `;` or `=` is read as a space: in an encoded folder's own name it
would be encoded. There, a folder in plain letters must also end in the text itself, so `/data/17+1` stays another folder. The first copy keeps
these signs, for a folder that has one in its name. In the text itself, `&name=` after a folder ends it, so the plain form in the problem's last
paragraph is found too.

**What follows, in LeafPeek's own lines.** `/data/17%20b/secret/x` is now cut at the known folder. Step 2 shortens the rest, so that it shows no
more than before: `<folder>…/x`.

**Folders found twice or overlapping.** The first and longest one gives the name, and nothing of the others is left in view.

**Where a long text is cut.** `Hide.longest` says how much more is read, so that no half of a folder is left. It grows to hold the new forms.

**The panel.** The thread that checks a plugin's drawing cleans the panel's texts once, after the check, with step 1 only, and only in a host that
hides. The whole panel, not only the error: the host cannot tell the library's text from the plugin's, and a plugin that shows an error it
caught itself is the same leak. Ids stay as they are, since a click sends them back.

## Acceptance criteria

1. Each text of the table, and the two more forms, has `<folder>` in place of the folder, with `theirs` on and off.
2. A folder with spaces, letters beyond English or an emoji in its name, and a Windows one, is found in an address after `%22` and in JSON
   inside an address.
3. Every existing case in `tests/test_hide.py` passes unchanged. A text with codes and no known folder comes out exactly as it went in, a
   folder beside a known one (`%2Fdata%2Faccounts%2F170`, `…%2F17%26co`) included.
4. A long text of folders in the new forms, cut at any place, shows no half of a folder.
5. The timing test holds for new hostile pieces: many percent signs, codes within codes, and broken codes.
6. In a host that hides, a plugin whose `draw` fails with a known folder in the error shows the error in its panel with the folder's name, and
   the ids of its buttons are unchanged. In a host that does not hide, the panel has the error whole.
7. `docs/displays.md`, `docs/plugins.md` and `docs/design.md` promise no more than these tests show.

## Risks

- **Time.** Up to four searches in place of one. Texts without `%` and `\` are read once, as before. The timing tests measure the rest.
- **More hidden than needed.** After an encoded folder, a space ends it: `%2Fdata%2F17%20old` becomes `<folder>%20old`, as `/data/17 old` does
  today in plain text. With plain slashes too: `/data/17%20old`.
- **What stays uncovered:**
  - a folder right after a letter, coded or not (`\u65e5/data/17`), which looks like a longer path;
  - a folder with plain slashes and `+` for a space, or `#`, right after it (`/data/17+now`), which looks like another folder;
  - codes more than three deep, `+` for a space encoded again (`%2B`), and the codes under Non-goals;
  - a Windows folder quoted three times or more (more than four backslashes between two parts), as before this change;
  - in a plugin's text, a Windows folder right after a sign in code, if a part of it is itself like a code of several letters (`\\x64`, `\\017`).
    To tell these apart would take one more copy or a pattern for each folder, for a rare text.
