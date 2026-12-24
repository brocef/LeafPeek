# Implement, round 2

After the independent review on the Mac, which found no wrong map.

- **217 was too high; at most 198 titles can be read.** By the measured gaps y touches the s of Henesys, the w of Sleepywood and the e of Decayed, and no entry holds these pairs, so 19 titles read as no map. The test had drawn such letters one column apart. It draws them now as the gaps say, and asks that such a title reads as nothing.
- "At most", since only 56 titles have every pair of letters measured; for the others the gap is worked out from other pairs.
- No picture in the folders counted so far shows one of the 19 (the folder `debug` was missed; see round 3). The task `win-minimap-letters` asks for Henesys, Sleepywood, Decayed Tunnel I and West Rocky Mountain I too, 13 maps in all. With them at most 346 titles can be read.
- **Still missing after the task:** `' * O X Y Z q`.
- **More pictures in the tests:** the open minimap of Free Market 3, 4, 5 and 7.

**Where the new letters come from** (all from stored Windows pictures):

| Title | New entries |
| --- | --- |
| Victoria Road, Tree Dungeon, Forest Up North VI | `,` `N` `U` `VI`, and `T` `h` |
| Kerning City Subway, Line 1 <Area 1> | `A` `L` `b`, and `1` |
| Hidden Street, Happyville | `vi`, and `l` |
| Victoria Road, Ellinia and Remains <Cliff> | `l` |
| Warning Street, The Swamp of Despair I and II | `T` `h` |
| Hidden Street, Free Market <1> <10> <13> <14> <3> <4> <5> <7> | `0` `1` `3` `4` `5` `7` |

`, 0 5 7 A L N U b VI vi` rest on one title each.

**Left for later:** `test_no_name_with_letters_hidden_inside_it_reads_as_another` skips the 13 names with VI or vi, since it draws letter by letter. The Mac's reviewer covered these letters in a run of their own.
