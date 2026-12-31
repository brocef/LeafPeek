# The Python tests of the screens before play, the Cash Shop and the window "Change Channel"

Where each test function of this part is covered. "Case" means a line of `before-play.jsonl`; `f:` names its function, and the words after it are in the case's name. "Sent" are the 240 whole pictures that `tools/answers_before_play.py sent` makes with the tests' own helpers (`login_screens.py`, `change_channel_screens.py`, `cash_shop_screen.py`, `chrome_like.py`), as the game draws them and as Chrome sends them. "Kept" are the recorded pictures of the data folder. Both are compared with `leafpeek-dev screens`. Kept pictures are compared only as they were recorded: where a test sends a recorded picture through the helpers for Chrome, or changes it first, that part is not compared, and the table says so.

## tests/test_before_play.py

| Test | Where |
|---|---|
| `test_the_book_is_found_and_given_at_its_normal_size` | f:screen "the book"; that it is not copied: `before_play.rs`, `a_picture_that_came_at_its_own_size_is_not_copied` |
| `test_noise_is_no_book` | f:screen "noise" |
| `test_a_picture_of_one_colour_is_no_book` | f:screen "one colour"; f:alike "one colour" |
| `test_one_mark_may_be_covered` | f:screen "without mark 0" to "3" |
| `test_two_covered_marks_are_too_many` | f:screen "without marks", all six pairs |
| `test_the_book_is_found_in_a_browser_s_pictures` | Sent; f:screen "a title bar", "doubled", "doubled with a title bar", "shaken" |
| `test_how_alike_the_marks_must_be` | f:screen "mark 0 just alike enough" and "not quite", for each mark |
| `test_what_is_no_colour_picture_of_whole_bytes_is_no_book_and_stops_nothing` | Not needed: a Rust picture has three bytes for each pixel by its type |
| `test_a_fading_book_is_still_the_book` | f:screen "faded" |
| `test_the_sizes_whose_places_were_measured` | f:measured |
| `test_the_book_at_2560_by_1440_is_given_as_it_came` | f:screen "at 2560 x 1440", "there with a title bar", "there doubled" (the answer has the size) |
| `test_at_2560_by_1440_too_one_mark_may_be_covered_and_not_two` | f:screen "at 2560 x 1440 without mark", "without marks" |
| `test_each_size_is_looked_at_with_its_own_places` | f:screen "the doubled book in a picture of 2560 x 1440", "the large book in a picture of 2732 x 1536", "doubled" |
| `test_only_small_pieces_are_made_smaller_unless_the_book_is_found` | Not needed: it holds the way of working, not an answer. `scores` in `before_play.rs` halves pieces only |
| `test_at_another_size_the_book_is_not_looked_for` | f:screen "another size", "one row too many"; f:measured |
| `test_the_real_screens` | Kept, and "Real screens" below; Sent has made ones |
| `test_the_real_screens_enlarged_to_2560_by_1440` | "Real screens" below, enlarged; f:screen "at 2560 x 1440" has a made one |

From `test_at_first_nothing_is_known` to `test_in_play_the_book_is_not_looked_for` the tests ask the engine (`leafpeek/engine/before_play.py`), not the reader. They belong to the engine's list:
`test_at_first_nothing_is_known`, `test_one_picture_of_the_book_is_enough_and_so_is_one_of_the_game`, `test_a_status_bar_that_is_covered_is_the_game`, `test_a_level_that_does_not_read_is_the_game`, `test_something_else_ends_it_after_two_seconds`, `test_one_picture_of_something_else_is_not_enough_however_late`, `test_the_book_between_them_starts_the_two_seconds_anew`, `test_the_book_at_2560_by_1440_begins_it`, `test_time_without_a_picture_is_not_time_of_something_else`, `test_something_else_does_not_begin_it`, `test_without_a_picture_all_stays`, `test_a_window_that_is_gone_begins_anew`, `test_a_window_that_was_replaced_begins_anew`, `test_only_the_game_counts_in_a_picture_sent_in_parts`, `test_a_whole_picture_sent_again_can_begin_and_end_it`, `test_a_picture_sent_again_is_no_second_picture_of_something_else`, `test_a_difference_of_the_whole_picture_is_a_whole_picture`, `test_play_is_told_only_of_the_last_picture`, `test_in_play_the_book_is_not_looked_for`.

## tests/test_world_channel.py

| Test | Where |
|---|---|
| `test_each_channel_gives_its_own_number` | f:screen "channel 1" to "channel 40"; Sent has each third with the pointer's hand over the ring |
| `test_without_a_ring_no_channel` | f:screen "no ring" |
| `test_under_the_box_only_the_channels_beside_it_are_read` | f:screen "channel … under the box", all 40 |
| `test_two_rings_are_none` | f:screen "two rings", "240 pixels of a second ring", "241 …" |
| `test_half_a_ring_is_none` | f:screen "511 pixels of a ring of 602", "512 …" |
| `test_a_channel_must_exist` | f:screen "Zenith, a ring around …"; "the last channel's own label … beside its ring" |
| `test_channels_that_stand_elsewhere_are_not_read` | f:screen "the channels 6 pixels beside their places" |
| `test_four_labels_prove_the_channels_and_three_do_not` | f:screen "3 labels", "4 labels" |
| `test_a_world_that_leafpeek_does_not_know_has_no_name` | f:screen "an unknown world" |
| `test_how_alike_a_sign_and_a_name_must_be` | f:screen "a sign just alike enough", "a name …", "the box's heading …" |
| `test_what_is_as_much_one_as_the_other_is_neither` | f:screen "a sign just ahead of the next", "not quite ahead" |
| `test_a_longer_name_is_another_world` | f:screen "a dot beside the name", at each corner of the paper |
| `test_how_even_the_paper_beside_the_name_must_be` | f:screen "paper 59 darker beside the name", 60, 61 |
| `test_the_scroll_between_two_worlds` | f:screen "the empty scroll" |
| `test_the_other_screens` | f:screen "the login", "the characters", "the sign is late", "no sign" |
| `test_a_covered_sign_over_the_channels_is_still_the_channels` | f:screen "the channels without their sign" |
| `test_one_end_of_the_scroll_may_be_covered`, `test_a_scroll_that_cannot_be_told` | f:screen "end 0 of the scroll just alike by 0.8", 0.4, "not quite", for each end alone |
| `test_at_2560_by_1440_all_but_the_channel_is_read` | f:screen "at 2560 x 1440, …"; Sent "large-…" |
| `test_at_2560_by_1440_another_world_gives_no_name` | f:screen "at 2560 x 1440, an unknown world", "…, Windia 2", "…, Zenith 2" |
| `test_no_label_at_2560_by_1440_gives_a_channel` | f:screen "at 2560 x 1440, a ring": `grid` is false. That the labels are not asked for there is one line of `read` |
| `test_a_picture_without_known_places_says_nothing` | `world_channel.rs`, `a_picture_of_a_size_that_is_not_known_says_nothing`; f:screen "another size" (`as_it_came`) |
| `test_the_pieces_show_nothing_of_a_player` | Not needed: Rust takes the same files. The ring's size and number of pixels: `world_channel.rs`, `the_box_hides_a_part_of_these_channels_rings` |
| `test_the_owner_s_pictures_at_2560_by_1440`, `test_the_real_screens` | Kept, and "Real screens" below; Sent has made ones |
| `test_a_blurred_capture_gives_the_world_and_no_channel` | Kept |
| `test_the_whole_reading_takes_at_most_5_ms` | Not written again: a limit of time. See the report of this part |
| `test_the_ring_s_red_is_neither_the_bars_orange_nor_their_pink` | f:red |

## tests/test_change_channel.py

| Test | Where |
|---|---|
| `test_each_channel_reads_as_itself_alone_and_with_another_one_clicked` | f:channel_window "channel 1" to "channel 40", "… with another clicked" |
| `test_a_lighter_button_may_be_the_dark_one_under_the_mouse` | "one lighter button, none dark" |
| `test_two_dark_buttons_give_nothing` | "two dark ones" |
| `test_two_windows_give_nothing` | "another window below" |
| `test_in_a_browser_s_pictures_at_double_size`, `test_in_a_browser_s_pictures_at_normal_size` | Sent "window-…"; "doubled", "shaken by …", and the cases at each limit of nearness |
| `test_a_browser_s_window_is_found_at_every_column` | "the window at column 0" to "16", also up to the picture's edge |
| `test_a_browser_s_picture_without_the_two_bars_is_not_searched` | "the row's colour alone, …"; "the bar beside the name only at column …" |
| `test_a_covered_button_leaves_the_channel_unknown` | "a cover: …", "the dark one under a cover" |
| `test_a_cover_over_other_buttons_does_not_hide_the_dark_one` | "a cover elsewhere, and one is dark" |
| `test_half_a_button_is_never_another_channel` | "a plain button of 543 pixels", 544, 1156, 1157; the same for blue and dark |
| `test_the_pointer_s_hand_anywhere_on_the_window` | The same cases: a hand only takes pixels away from a button |
| `test_a_world_whose_name_is_not_known_gives_nothing` | "a longer name", "a dot on the name …", "the name is just too far", "the bar is just too far" |
| `test_no_window_and_one_that_reaches_over_the_edge` | "no window", "cut off below", "just not cut off", "cut off at the right" |
| `test_its_value_makes_no_events` | By reading only: `ChannelPanel::values` in `change_channel.rs` says `ValueDefinition::quiet`, and `accept` in `rust/engine/src/state.rs` then makes no event. No book has an engine's run with this window yet |
| `test_the_owner_s_recording` | Kept, as the own picture |
| `test_the_owner_s_recording_as_a_browser_sends_it` | Kept, and "Real screens" below; Sent "window-…" has made ones |
| `test_the_engine_s_readers_find_it_in_a_doubled_picture` | "doubled" |

## tests/test_cash_shop.py

| Test | Where |
|---|---|
| `test_each_recorded_picture_is_recognised` | Sent "shop-105", 118, 131; f:screen "the Cash Shop, faded", "a title bar", "doubled" |
| `test_a_picture_that_was_sent_small_is_recognised` | `rust/frames/tests/sent_small.rs`: the same name, from each start, averaged and by every other pixel. The limit of likeness: f:screen "the Cash Shop, mark 0 just alike enough" |
| `test_one_mark_may_be_covered_and_not_two` | f:screen "the Cash Shop without mark …", "without marks …" |
| `test_the_screens_before_play_are_not_the_cash_shop` | f:screen: every case answers `cash_shop` too |
| `test_what_is_not_recognised` | f:screen "2560 x 1440, noise", "…, black", "…, one colour", "the Cash Shop, 8 rows lower", "…, 8 columns to the right", "…, another size", "…, drawn smaller inside". Made 1920 x 1080: only its size counts, f:measured has others that are not known. No grey picture or one of other numbers exists in Rust |

## tests/test_channels_under_box.py

| Test | Where |
|---|---|
| `test_a_real_ring_under_the_real_box_is_read_beside_it` | "Real screens" below, with the ring in 18 channels, with and without the hand; f:screen "channel … under the box" has made pictures |
| `test_where_the_box_lies` | It asks the recorded pictures and not the reader. The box's place: f:box_over and f:constant "world_channel:BOX" |
| `test_half_of_what_the_box_leaves_is_none` | f:screen "channel 11 under the box, half of the rest covered", 12, 13, 14 |
| `test_without_the_box_the_whole_ring_is_asked_for` | f:screen "the box without its heading" (channel 12), "channel 11 under the box without its heading", 13, 14 |
| `test_a_label_under_the_box_proves_no_channel` | f:screen "channel 11 under the box, the last one is 11", 12, 14, 15 |
| `test_no_order_of_clicks_gives_a_wrong_channel_that_gave_none_before`, `test_a_ring_half_hidden_gets_no_more_time_than_one_without_the_box`, `test_a_refusal_and_then_a_channel_that_the_box_hides` | The engine's (`leafpeek/engine/whereabouts.py`) |

`tests/test_measure_cash_shop.py` tests a developers' tool, and `tests/test_overlay_before_play.py` the overlay; neither is of this part.

## Planted faults that no case notices

`python tools/rust_faults.py before_play world_channel change_channel cash_shop --book before-play` planted 257 faults on 27 December 2026; 223 were noticed. One more, `<` for `<=` beside the last label (`exists` in `world_channel.rs`), is noticed since the case "the last channel's own label is alike as a whole, but not beside its ring" was added: a label can be alike enough as a whole while its part beside the ring is not. The other 33:

- **`>` for `>=` beside a likeness (9):** no likeness is exactly 0.9, 0.8, 0.97 or 0.4, and no two are exactly 0.15 apart. The cases stand 0.0003 on either side.
- **The ring's shares (5):** 0.85 and 0.4 of the ring's 602 pixels, or of what the box leaves of it, are no whole number of pixels. Of each channel's ring the box leaves two thirds or more, or a twelfth or less, so half, 0.48 and 0.52 say the same.
- **More channels than 40, and other room for a list (7):** a 41st cell has no label, no button and no ring.
- **Whole numbers divided (2):** 41 / 8 and 40 / 7 are 5, as 40 / 8 is.
- **The ring's file, and its soft edge (3):** the file has only 0 and 255, and a narrower edge leaves the same pixels of a label free.
- **The search for the two bars (2):** one more black column, and a window of four columns of which four are asked, change nothing.
- **Never reached (5):** a piece smaller than its mark, a fifth mark, and paper that is black all over.

## Real screens

On 28 December 2026 the recorded screens of these tests were compared once more, in the forms in which the tests give them to Python: 389 pictures of the recordings that the tests name, 36 of them with a ring drawn in
as `test_a_real_ring_under_the_real_box_is_read_beside_it` draws it. Each was taken as it is, as Chrome on a Mac sends it, with a title bar, at double size, as Chrome on Windows sends it, and (at 1366 x 768) enlarged to
2560 x 1440. These 2,334 pictures gave the same in Rust and Python by `leafpeek-dev screens`: 1,002 with the book, 180 with a ring, 64 with a channel in the window "Change Channel". They hold players' names, so
they were made outside the repository and deleted afterwards.
