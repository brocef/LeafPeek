# How long fighting goes without a sign

Measured on 2 January 2027 on the Windows PC, from recordings in the owner's data folder, which are named here by their folders only. A sign is EXP that rises, MP that falls or HP that falls.

**How:** every recording was looked through by eye, one picture every 2.5 seconds and one every 0.75 seconds where it was unclear. "Hunting" is a character that hits monsters again and again, with the short walks and climbs between them. It was told by attacks and damage numbers, and not by EXP. The values are those that LeafPeek read.

| Kind | Time | From |
|---|---|---|
| Hunting | 464 s | `browser-gain-frames` (269 s), `win-fonts-gain-messages-1` (95 s), `dimlit-path-20261228` (50 s), `fast-fight` (30 s), `auto-new-level-digit-20261214-085210` (20 s) |
| On the way between maps | 44 s | `win-fonts-gain-messages-1` |
| Not fighting | 692 s | 27 recordings: town, shops, inventory, login, waiting, standing still |
| Market, from a browser | 769 s | `player-shops-20261219`, pictures up to about a minute apart |
| Town with bosses let loose | 126 s | four `auto-died-20261221-*`. The player's character cannot be made out in the crowd, so this is in neither group |

## Gaps between signs while hunting, in seconds

| Sign | Gaps | Middle | 90 of 100 | 95 | 99 | Longest |
|---|---|---|---|---|---|---|
| EXP up | 265 | 1.1 | 2.3 | 4.3 | 8.8 | 14.5 |
| MP down | 205 | 1.2 | 4.5 | 5.7 | 8.3 | 14.8 |
| HP down | 15 | 15.7 | 42.9 | 80.8 | 80.8 | 80.8 |
| EXP or HP (nobody's MP) | 272 | 1.1 | 2.3 | 4.2 | 8.8 | 14.5 |
| **any of the three** | 344 | 1.1 | 2.2 | 2.4 | 7.6 | **14.5** |

The browser recording was in a party on a crowded map, and has most of the short gaps. The four others alone: 0.7 / 3.7 / 6.0 / 10.0 / 14.5 for any sign. With the way between maps the longest gap is 23.4 s.

## Wrong pauses while hunting, and the share of the time that they cost

The whole gap is lost. Pauses that cost less than 3 s are in the share only.

| Sign | 5 s | 10 s | 15 s | 20 s | 30 s |
|---|---|---|---|---|---|
| EXP up | 16, 26% | 2, 5% | 0, 1% | 0, 1% | 0, 0% |
| MP down | 20, 30% | 3, 7% | 1, 1% | 1, 1% | 1, 1% |
| HP down | 17, 95% | 13, 89% | 11, 83% | 9, 77% | 5, 55% |
| EXP or HP | 15, 25% | 1, 4% | 0, 1% | 0, 1% | 0, 0% |
| **any of the three** | 12, 19% | **1, 4%** | 0, 1% | **0, 1%** | 0, 0% |
| any, with the way between maps | 15, 26% | 2, 8% | 1, 5% | 1, 5% | 0, 0% |

At 10 s a second gap was exactly 10.0 s long.

## Signs without fighting

11 in 24.4 minutes (not fighting and market):

- **EXP, 3:** from the party, while the character walked (`dimlit-path-20261228`).
- **MP, 5:** skills that are no attack, twice in `dimlit-path-20261228`, once in a hut (`auto-new-level-digit-20261213-120948`) and once in the market. The fifth, 0.1 s before the labelled end of a fight, is the fight's own, so 10 signs are truly false.
- **HP, 3:** two hits on a character left standing, 7.1 s apart, until it died (`auto-died-20261213-124227`); and a skill that costs 30 HP and 30 MP at once.

## Which signs may start the time

How many seconds run for good, with a limit of 20 s and the time taken back to the last sign. 10 s gives the same, but for the two figures in brackets.

| Rule | Not fighting (692 s) | Town with bosses (126 s), with MP | The same town, no MP used | Hunting (464 s) |
|---|---|---|---|---|
| **Each of the three starts it** | 25.2 | 65.4 | 36.6 (11.2) | 445.7 (431.2) |
| EXP and MP start it, HP only keeps it going | 18.1 | 56.9 | 0 | 445.7 |
| EXP alone starts it, MP and HP keep it going | 11.2 | 0 | 0 | 439.3 |

- HP as a start costs 7.1 s more, all from the character left standing. A single false sign costs nothing, since the time runs only between two signs.
- Hunting is below 464 s also because each of the 7 stretches begins at its first sign and ends at its last.

## What was not seen

- **A boss or a long fight with normal attacks only.** The longest time between two EXP gains with hits seen was 8.0 s; the longest from a first attack to its gain 7.0 s, with four attacks. So a monster that takes about three times as long outlasts 20 s.
- Another job than one that pays MP for nearly every attack. Hunting alone for long. A map with few monsters.
- A fall from a height, poison, EXP from a quest.
- A whole evening: the kept sessions hold sums without times.

The choice between 15, 20 and 30 s rests on two gaps, 14.5 and 23.4 s, both from one recording. The labels are one reader's judgement.
