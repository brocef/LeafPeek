# Review round 5 of the spec (23 December 2026)

The owner, while playing with part 1: pieces of one kind and price "are distinct because they are in different slots in the shop", and "it should not show 2 of 2". So alike rows are no longer counted,
neither in a visit nor between two.

| Question | Decided | By |
|---|---|---|
| What is a piece known by? | Its slot, its true place in the whole list | the owner |
| `1 of 2 checked`, and round 4's counting for later visits | Gone. A check is taken over by slot | the owner |
| `checks` has one column `slot`, empty while not certain | As built | the owner's session |
| A piece taken out between two visits | The fewest changes that explain both lists; where they leave a doubt, the row asks | this round |
| A last page at `7?` | Tried as each page it can be. Else every shop of two pages would ask again for its second one | this round |
| A shop set up anew: more than a third changed | Only a piece that is the one of its kind, then and now, keeps its check | this round |
| Where the older slots come from | A new table `slots`, with what each slot showed. Slots not seen are carried on from the visit before | this round |
| Two checks made from one picture | They get different times: item, price, bundle and time tell a piece, and today two alike rows can share all four | this round |
| A row that sells in the own shop | The finished part's check says for sale, as its listing does | code review of part 1 |
| An older database opened for reading only, and an older program | It may lack the tables; the older program is tried by writing a visit | Codex, findings 3 and 5 |

**Codex's finding 2,** a check that stays with a slot when the rows move up, is settled in a visit by part 1 as built, and between visits by the fewest changes.

## The model
2,000 made-up shops of 1 to 16 rows for each line, four visits each, pages of six. In between up to three changes, as in round 4: a sale, a piece taken out or put up, an alike one put up, sold rows cleared, a
new price. In 3 of 10 visits only some pages are seen, and 3 of 100 rows are not read. "Set up anew": in 1 of 5 visits the pieces for sale stand in another order, with a few new ones. Each cell: rows hovered
before that ask again, for sale and sold together, then checks that went to a piece with other numbers.

| Alike rows | Between the visits | Counting (round 4) | The same slot, nothing else asked | Fewest changes, but `7?` asks again | **Chosen** |
|---|---|---|---|---|---|
| rare | only sales | 777 of 34,052; 57 | 5,650 of 34,217; 0 | 6,384 of 34,691; 0 | **0 of 33,939; 0** |
| rare | all changes | 1,243 of 32,559; 97 | 8,630 of 31,811; 17 | 6,492 of 32,744; 1 | **757 of 32,968; 9** |
| rare | and set up anew | 1,097 of 29,107; 143 | 11,681 of 29,855; 69 | 6,909 of 29,999; 16 | **1,359 of 30,644; 46** |
| common | only sales | 8,756 of 31,101; 471 | 5,781 of 34,147; 1 | 6,371 of 34,343; 3 | **9 of 34,291; 0** |
| common | all changes | 7,987 of 29,359; 620 | 8,415 of 32,108; 373 | 7,153 of 31,739; 52 | **1,425 of 32,470; 41** |
| common | and set up anew | 7,992 of 26,865; 675 | 10,634 of 29,103; 870 | 9,839 of 29,812; 184 | **6,014 of 29,554; 203** |
| every row | only sales | 23,322 of 32,624; 267 | 5,903 of 33,596; 3 | 6,258 of 33,855; 23 | **17 of 34,227; 4** |
| every row | all changes | 20,802 of 30,336; 337 | 6,977 of 32,349; 2,442 | 8,624 of 32,442; 559 | **3,975 of 32,565; 337** |
| every row | and set up anew | 20,728 of 28,899; 263 | 7,615 of 28,944; 5,596 | 10,175 of 29,192; 2,474 | **6,616 of 29,961; 2,448** |

- **The same slot alone is not enough:** where every row is alike, 2,442 of 26,337 checks go to a piece with other numbers, since a piece taken out changes no row in sight. The chosen rule gives 337 of 28,790.
- **Worse than the counting:** a shop of alike rows that is set up anew, 2,448 wrong of 24,516 checks against 263 of 8,310. The counting asked for nearly everything there. How often shops are set up
  anew is not known; 1 in 5 is a guess. In the records alike rows are 11 of 226 cases and 28 of 401 (round 4).
- **Half or a third?** With half as the limit in place of a third, more wrong checks where shops are set up anew and alike rows are common (463 against 235 in an earlier run), and fewer rows that ask (5,201 against 6,032).
- **Counting put-up rows when the last page is placed** took the wrong ones, where every row is alike, from 690 to 337.

**The page** was measured with today's page, the new column and the new table, made-up shops, and the host's own count (spec 2).
**An older LeafPeek** (bb8ec8c1) wrote and rewrote a visit in a database with `checks` and `slots`; the newer one then found its listings, and both tables as they were.

**Cut from the spec:** the rules of the tie in full and their counts in made-up lists (`docs/design.md` and rounds 1 to 3), and round 4's counting table. The numbers come from `later5.py`, `cases5.py` and `pagesize2.py` in the
author's scratch folder, with a fixed seed.
