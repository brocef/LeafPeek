# Spec: names with a curly apostrophe are read in shop rows and descriptions

Written on 23 December 2026, after the change was built and merged (63ad4645). It says what was built.

## Capability changes

None. It is a repair of what LeafPeek already claims to read.

## Problem

"Zelya’s Golden Statue" read neither in a shop's row nor in its description, in a report of the owner's from the Windows PC (22 December 2026). A row that does not read loses its price in the Market Analyzer.
The item table has five names with this apostrophe: Nyroth’s Mystery Deco Box, Zelya’s Bronze, Golden and Platinum Statue, and Hearthkeeper’s Lantern.

**The cause:** in these two places the game draws the curly apostrophe with the straight one's ink and one more empty column after it. LeafPeek knew only the narrower one, so the rest of the name stood one column off.

## Goals

- The five names are read in a player's shop, in an NPC's shop and in a description's name.
- No other text gets a second reading.

## Non-goals

- **Gain messages are not mended.** They still take the straight apostrophe's width. If the game draws the wider one there too, gaining one of the five items goes unread. No picture shows how it is drawn there.
- Map titles: the item of 14 December.

## Design

- The letters with the wider apostrophe are tried only where the usual ones read nothing (`gain_messages.with_curly` and `shop_texts`).
- The text that is read has a straight apostrophe, the form in which names are looked up.

## Acceptance criteria

1. Each of the five names, drawn with the wider apostrophe, is read in a row of a player's shop, in a row of an NPC's shop and as a description's name.
2. A text that reads with the straight apostrophe has one reading, as before.
3. The real row from the owner's report reads as Zelya’s Golden Statue.

## Risks

- **On the Mac** no picture shows the curly apostrophe. It is assumed to be drawn alike there.
- Only one of the five names was seen in a real picture. The others are tested with drawn letters.
