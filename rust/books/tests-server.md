# The Python tests of the page's server, the overlay's connection with a page, the icons, the logs and what LeafPeek tells

Where each test function of this part is covered. "book" is followed by the functions of `server.jsonl` (`tools/answers_server.py`). `pages.rs` is in `rust/server/tests/` and `link.rs` in `rust/link/tests/`. `page_link/`, `port.rs` and `sending.rs` are in `rust/link/src/`, the other Rust files in `rust/server/src/`. "Host" means that the test asks the host, a plugin or the whole program: it belongs to the list of that part.

In other files: `tests/test_item_icons.py` (which picture an item has, and the command that makes the list), `tests/test_item_icons_host.py` and `tests/test_item_icons_overlay.py` belong to the tables, the host and the overlay. What `diagnostics.py` decides is in the book under watcher and notice; its tests in `tests/test_run.py` and `tests/test_clips.py` go through the program and the recorder.

These hold a rule that no Python test names. `link.rs`: `sending_never_waits_for_what_is_being_told`, `after_closing_nothing_is_told_any_more`, `the_overlay_s_random_bytes_are_new_each_time`, `who_has_joined_stays_beyond_the_time_for_proving`, `joining_by_the_key_writes_no_new_one_and_leaves_the_code`, `a_request_may_come_letter_by_letter_but_not_in_a_line_without_end`. `item_icons/tests.rs`: `a_kept_icon_that_is_a_pipe_stops_no_other`, `of_a_kept_icon_no_more_is_read_than_an_icon_may_have`, `a_folder_that_became_read_only_is_said_though_an_older_icon_is_there`. The book, message: a text whose letters are the bytes of UTF-16 or UTF-32.

## tests/test_page_link.py

| Test | Where |
|---|---|
| `test_the_proofs_and_the_key_are_those_of_the_examples` | book: proofs, written |
| `test_a_proof_holds_the_port` | `link.rs`: `a_wrong_proof_ends_the_connection_and_is_logged_once_without_it` |
| `test_only_the_page_itself_gets_a_connection` | book: link request; `link.rs`: `only_the_page_itself_gets_a_connection` |
| `test_the_page_itself_gets_one` | book: link request; `link.rs`: `only_the_page_itself_gets_a_connection` |
| `test_a_page_joins_by_the_code_and_comes_back_by_the_key` | `link.rs`: the same name |
| `test_the_address_brings_the_code_behind_the_hash` | book: page address, written |
| `test_a_code_works_once` | `link.rs`: `a_code_works_once_and_not_after_10_minutes` |
| `test_of_two_that_greet_with_one_code_only_the_first_joins` | `link.rs`: `a_code_that_became_too_old_or_was_used_after_the_greeting_joins_nobody`, `a_code_works_once_and_not_after_10_minutes` |
| `test_a_code_is_too_old_after_10_minutes` | `link.rs`: `a_code_that_became_too_old_or_was_used_after_the_greeting_joins_nobody`, `a_code_works_once_and_not_after_10_minutes` |
| `test_a_code_still_works_just_before` | `link.rs`: `a_code_works_once_and_not_after_10_minutes` |
| `test_a_key_that_another_joining_replaced_while_its_page_greeted_is_refused` | `link.rs`: the same name |
| `test_a_key_that_cannot_be_saved_joins_nobody_and_leaves_the_code` | `link.rs`: `a_file_of_keys_that_cannot_be_read_is_not_written_over_and_joins_nobody` |
| `test_a_wrong_proof_ends_the_connection_and_nothing_is_drawn` | `link.rs`: `a_wrong_proof_ends_the_connection_and_is_logged_once_without_it` |
| `test_anything_else_than_a_proof_ends_the_connection` | `link.rs`: `a_wrong_proof_ends_the_connection_and_is_logged_once_without_it` |
| `test_a_wrong_greeting_gets_no_answer` | `link.rs`: `a_wrong_greeting_gets_no_answer_and_who_has_no_secret_learns_nothing`; book: message |
| `test_who_has_no_secret_cannot_tell_whether_the_overlay_has_one` | `link.rs`: `a_wrong_greeting_gets_no_answer_and_who_has_no_secret_learns_nothing`, also that no secret that can be guessed stands in its place; book: message |
| `test_a_failed_joining_leaves_the_old_key` | `link.rs`: `a_wrong_proof_ends_the_connection_and_is_logged_once_without_it` |
| `test_who_proves_nothing_in_time_is_out` | `link.rs`: `who_proves_nothing_in_time_is_out_whatever_it_did` |
| `test_the_seconds_count_for_the_whole_joining_and_not_for_each_message` | `link.rs`: `who_proves_nothing_in_time_is_out_whatever_it_did` |
| `test_who_never_reads_the_answers_is_out_in_time_and_the_page_joins` | `link.rs`: `who_never_reads_the_answers_is_out_in_time` |
| `test_the_places_are_free_in_time_even_where_a_cut_ends_nothing` | Not needed: it holds the package `websockets`, which Rust does not use |
| `test_the_overlay_ends_in_time_while_others_say_nothing` | `link.rs`: `closing_sends_what_waits_and_gives_the_port_back` |
| `test_no_thread_and_no_socket_is_left_of_who_says_nothing_once_the_time_is_over` | `link.rs`: `who_proves_nothing_in_time_is_out_whatever_it_did`; `page_link/tests.rs`: `an_ended_connection_is_forgotten_with_its_socket` |
| `test_the_package_still_has_what_cut_wakes_its_reading_thread_with` | Not needed: it holds the package `websockets`, which Rust does not use |
| `test_a_connection_that_is_cut_while_it_is_being_made_ends` | Not needed: a connection is counted, and can be cut, before anything is read from it |
| `test_only_four_at_once_may_have_proved_nothing` | `link.rs`: the same name |
| `test_what_a_page_says_is_told_and_what_the_overlay_says_is_sent` | `link.rs`: `what_a_page_says_is_told_and_what_the_overlay_says_is_sent` |
| `test_what_is_no_message_ends_the_connection` | book: message; `link.rs`: `what_is_no_message_ends_the_connection`, `a_message_may_have_one_megabyte_and_not_a_byte_more` |
| `test_a_number_that_is_none_is_no_message` | book: message; `link.rs`: `what_is_no_message_ends_the_connection` |
| `test_a_view_that_can_be_drawn_fits` | book: message (`fits`) |
| `test_any_other_does_not` | book: message (`fits`) |
| `test_a_view_that_does_not_fit_is_passed_over_and_logged_once` | `link.rs`: `what_a_page_says_is_told_and_what_the_overlay_says_is_sent` |
| `test_a_view_of_nearly_one_megabyte_arrives` | `link.rs`: the same name |
| `test_a_page_that_reads_nothing_more_is_gone_in_time` | `link.rs`: `a_page_that_does_not_take_a_message_in_time_is_cut_off` |
| `test_the_overlay_ends_in_time_while_a_page_reads_nothing` | `link.rs`: `closing_does_not_wait_long_for_a_page_that_reads_nothing` |
| `test_the_overlay_does_not_wait_long_for_a_page_that_does_not_answer` | `link.rs`: `closing_does_not_wait_long_for_a_page_that_reads_nothing` |
| `test_the_page_that_joins_last_takes_over_and_the_first_is_told` | `link.rs`: the same name |
| `test_nothing_of_a_page_counts_once_another_took_over` | `link.rs`: `the_page_that_joins_last_takes_over_and_the_first_is_told` |
| `test_a_page_that_reads_nothing_is_cut_off_and_holds_nothing_up` | `link.rs`: `timing_a_page_that_reads_nothing_is_cut_off_and_holds_nothing_up` |
| `test_another_number_of_the_connection_is_told_after_the_proof_and_joins_nobody` | `link.rs`: the same name |
| `test_another_number_says_nothing_while_a_fitting_page_is_there` | `link.rs`: `another_number_of_the_connection_is_told_after_the_proof_and_joins_nobody` |
| `test_closing_sends_what_waits_and_gives_the_port_back` | `link.rs`: `closing_sends_what_waits_and_gives_the_port_back` |
| `test_an_overlay_whose_port_fails_says_so_and_keeps_the_page_that_is_there` | `link.rs`: `an_overlay_whose_port_fails_says_so`, `a_page_that_is_there_stays_when_the_port_fails` |
| `test_closing_is_no_failure_of_the_port` | `link.rs`: `closing_sends_what_waits_and_gives_the_port_back` |
| `test_neither_code_nor_key_is_logged_or_shown` | `link.rs`: `neither_code_nor_key_is_logged` |
| `test_an_error_in_the_overlay_is_logged_by_its_name_alone` | Not needed: no part of a connection can raise an error past its own thread |
| `test_whoever_knocks_again_and_again_does_not_fill_the_log` | `link.rs`: `a_wrong_proof_ends_the_connection_and_is_logged_once_without_it` |
| `test_only_the_player_can_read_the_keys` | `link.rs`: `only_the_player_can_read_the_keys_and_those_of_other_pages_stay` |
| `test_a_damaged_file_of_keys_knows_nobody_and_is_written_anew` | `link.rs`: `a_damaged_file_of_keys_knows_nobody_is_logged_once_and_is_written_anew` |
| `test_a_damaged_file_of_keys_is_logged_once_in_a_run` | `link.rs`: `a_damaged_file_of_keys_knows_nobody_is_logged_once_and_is_written_anew` |
| `test_what_an_overlay_that_was_stopped_while_writing_left_is_deleted_once_the_port_is_taken` | `link.rs`: `what_an_overlay_that_was_stopped_while_writing_left_is_deleted` |
| `test_what_is_deleted_has_the_name_that_writing_gives` | `page_link/secrets.rs`: `tidying_looks_for_the_name_that_writing_gives` |
| `test_a_file_of_keys_that_cannot_be_read_is_not_written_over` | `link.rs`: `a_file_of_keys_that_cannot_be_read_is_not_written_over_and_joins_nobody` |
| `test_it_listens_on_this_computer_alone` | `link.rs`: `it_listens_on_this_computer_alone`, by the address that is asked for, so that no test opens a port on another |
| `test_a_second_overlay_does_not_get_the_port` | `link.rs`: `a_second_overlay_does_not_get_the_port`; `pages.rs`: `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_nor_does_an_overlay_get_the_port_of_another_program` | `link.rs`: `a_second_overlay_does_not_get_the_port`; `pages.rs`: `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_no_other_program_gets_the_port_while_the_overlay_runs` | `link.rs`: `a_second_overlay_does_not_get_the_port`; `pages.rs`: `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_an_address_is_cut_to_what_a_browser_writes_in_origin` | book: page address |
| `test_any_other_address_is_refused_in_one_line_that_does_not_repeat_it` | book: page address |

## tests/test_quiet_server.py

| Test | Where |
|---|---|
| `test_this_computer_s_two_names_with_the_server_s_port_are_its_own` | book: names, address, network |
| `test_every_other_host_is_refused` | book: names, address, network |
| `test_a_post_from_the_page_its_own_host_names_is_taken` | book: names, address, network |
| `test_a_rebinding_pair_is_refused` | book: names, address, network |
| `test_an_origin_that_is_not_the_page_its_host_names_is_refused` | book: names, address, network |
| `test_an_address_on_a_home_network_is_taken` | book: names, address, network |
| `test_every_other_address_is_not_taken` | book: names, address, network |
| `test_a_list_with_an_address_not_taken_is_refused_with_one_line_naming_it` | book: names, address, network |
| `test_the_list_keeps_the_order_given_and_each_address_once` | book: names, address, network |
| `test_the_app_s_list_starts_with_the_share_s_computer` | book: names, address, network |
| `test_the_app_with_no_address_and_a_share_it_cannot_let_in_is_refused` | book: names, address, network |
| `test_a_list_with_nothing_in_it_is_refused` | book: names, address, network |
| `test_this_computer_is_any_loopback_address` | book: names, address, network |
| `test_who_names_the_list` | book: names, address, network |
| `test_the_arrived_at_address_is_own_only_when_given` | book: names, address, network |
| `test_the_arrived_at_address_without_the_port_or_with_another_is_refused` | book: names, address, network |
| `test_every_host_refused_before_is_refused_with_an_extra_name` | book: names, address, network |
| `test_this_computer_s_network_address_is_printed_only_when_it_is_on_a_home_network` | `quiet_server.rs`: `the_network_address_is_one_that_a_list_could_hold` |
| `test_the_network_address_is_found_without_sending_anything` | `quiet_server.rs`: `the_network_address_is_one_that_a_list_could_hold` |
| `test_without_a_list_the_server_is_bound_to_this_computer_only` | `quiet_server.rs`: `only_this_computer_and_those_listed_get_in`; `pages.rs`: `with_a_list_the_address_that_a_connection_arrived_at_is_known` |
| `test_with_a_list_the_server_is_bound_everywhere` | `quiet_server.rs`: `only_this_computer_and_those_listed_get_in`; `pages.rs`: `with_a_list_the_address_that_a_connection_arrived_at_is_known` |
| `test_everywhere_is_every_ipv4_address` | `quiet_server.rs`: `only_this_computer_and_those_listed_get_in`; `pages.rs`: `with_a_list_the_address_that_a_connection_arrived_at_is_known` |
| `test_a_listed_peer_and_this_computer_are_answered` | `quiet_server.rs`: `a_stranger_is_closed_unread_and_who_is_listed_does_not_count_as_this_computer`, `only_this_computer_and_those_listed_get_in` |
| `test_a_peer_not_listed_is_closed_without_an_answer` | `quiet_server.rs`: `a_stranger_is_closed_unread_and_who_is_listed_does_not_count_as_this_computer`, `only_this_computer_and_those_listed_get_in` |
| `test_without_a_list_a_network_peer_is_closed_without_an_answer` | `quiet_server.rs`: `a_stranger_is_closed_unread_and_who_is_listed_does_not_count_as_this_computer`, `only_this_computer_and_those_listed_get_in` |
| `test_the_peer_check_never_raises` | `quiet_server.rs`: `a_stranger_is_closed_unread_and_who_is_listed_does_not_count_as_this_computer`, `only_this_computer_and_those_listed_get_in` |
| `test_the_peer_comes_from_the_connection_not_from_a_header` | `quiet_server.rs`: `a_stranger_is_closed_unread_and_who_is_listed_does_not_count_as_this_computer`, `only_this_computer_and_those_listed_get_in` |
| `test_the_extra_name_is_asked_only_with_a_list_and_a_failure_gives_none` | `quiet_server.rs`: `only_this_computer_and_those_listed_get_in`; `pages.rs`: `with_a_list_the_address_that_a_connection_arrived_at_is_known` |

## tests/test_web_page.py

| Test | Where |
|---|---|
| `test_a_server_bound_first_answers_the_view_once_started` | `pages.rs`: `it_answers_from_start_to_stop_and_gives_the_port_back` |
| `test_start_says_where_the_page_is` | `pages.rs`: `start_says_where_the_page_is_and_who_else_it_is_for` |
| `test_a_second_server_on_the_same_port_is_refused` | `pages.rs`: `it_answers_from_start_to_stop_and_gives_the_port_back`, `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_a_port_another_program_listens_on_is_refused` | `pages.rs`: `it_answers_from_start_to_stop_and_gives_the_port_back`, `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_only_windows_keeps_a_port_to_itself` | The platform's: `Ports` stands in for it here |
| `test_every_leafpeek_server_keeps_its_port_to_itself` | `pages.rs`: `it_answers_from_start_to_stop_and_gives_the_port_back`, `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_a_refused_message_is_answered_with_the_host_s_reason` | book: page |
| `test_a_body_that_is_not_a_message_is_answered_with_one_sentence` | book: page |
| `test_a_length_that_is_not_plain_digits_is_answered_at_once_without_reading` | book: page |
| `test_a_length_above_ten_thousand_is_refused_without_reading` | book: page |
| `test_a_message_of_exactly_ten_thousand_bytes_is_still_taken` | book: page |
| `test_a_message_the_host_takes_and_the_page_itself_are_unchanged` | book: page |
| `test_a_reason_holding_half_a_letter_is_still_answered` | book: page |
| `test_the_every_part_plugin_draws_all_ten_types` | `rust/dev/tests/repository/copies.rs`: `the_web_tests_panels_are_ones_that_the_host_would_send`. The plugin itself was written in Python and is gone; its panel is the file that this test reads |
| `test_many_rows_fills_the_drawing_to_just_under_every_limit` | None, because the test plugin that drew them was written in Python and is gone. That the host counts all parts of a drawing together and refuses what is over a limit: `rust/host/tests/drawings.rs`: `the_limits_count_all_three_together` |
| `test_many_rows_stays_under_every_limit_after_a_search_and_paging` | None, because the test plugin that drew them was written in Python and is gone. That the host counts all parts of a drawing together and refuses what is over a limit: `rust/host/tests/drawings.rs`: `the_limits_count_all_three_together` |
| `test_many_rows_is_drawn_with_no_problem` | None, because the test plugin that drew them was written in Python and is gone. That the host counts all parts of a drawing together and refuses what is over a limit: `rust/host/tests/drawings.rs`: `the_limits_count_all_three_together`. A drawing that reaches the limits and is taken: book host-loop, evening "at the limits" |
| `test_the_web_tests_copy_of_the_core_s_declarations_is_the_host_s` | `rust/dev/tests/repository/copies.rs`: `the_web_tests_copy_of_the_core_s_settings_is_the_host_s` |
| `test_the_web_tests_copy_of_the_kill_counter_s_panel_is_what_it_draws` | `rust/dev/tests/repository/copies.rs`: `the_web_tests_panels_are_ones_that_the_host_would_send`. That a plugin draws this very panel is asked no more: the kill counter was written in Python and is gone |
| `test_run_reaches_the_plugin_s_file` | `rust/leafpeek/tests/run.rs`: `what_the_page_s_switch_and_form_send_reaches_each_file` |
| `test_each_kind_of_setting_the_form_sends_reaches_its_file` | `rust/leafpeek/tests/run.rs`: `what_the_page_s_switch_and_form_send_reaches_each_file`; every kind of setting: book host-loop, evening "settings" |
| `test_what_the_server_gives_in_each_connection_state` | Reading waits without pictures: book host-loop, evening "nothing at all". A stopped server: `rust/server/tests/pages.rs`: `it_answers_from_start_to_stop_and_gives_the_port_back`. No answer in time: the client's own wait, `web/library/test/connection.test.ts` |
| `test_the_app_is_served_with_no_node` | book: page |
| `test_only_a_plugin_s_own_page_is_served` | book: page |
| `test_nothing_else_names_a_file` | book: page |
| `test_the_page_opens_as_localhost_too` | book: page |
| `test_every_other_name_is_refused` | book: page |
| `test_an_origin_that_is_not_the_page_its_host_names_is_refused` | book: page |
| `test_every_app_file_has_the_policy_and_the_page_nothing_inline` | book: page |
| `test_the_list_of_the_build_is_read_on_every_request` | book: page |
| `test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served` | book: page |
| `test_an_own_page_that_cannot_be_read_is_404` | book: page |
| `test_a_web_folder_that_cannot_be_opened_leaves_the_view_answered_and_the_page_404` | book: page |
| `test_a_body_shorter_than_its_length_is_closed_without_an_answer` | `pages.rs`: `a_connection_that_stops_sending_is_closed_without_an_answer` |
| `test_a_connection_that_sends_nothing_is_closed` | `pages.rs`: `a_connection_that_stops_sending_is_closed_without_an_answer` |
| `test_every_leafpeek_server_limits_each_connection_to_ten_seconds` | `pages.rs`: `a_connection_that_stops_sending_is_closed_without_an_answer`, `who_does_not_read_the_answer_is_given_up`; `sending.rs`: `the_time_is_for_all_of_it_and_not_for_each_part` |
| `test_a_time_out_is_ordinary_and_prints_nothing` | `pages.rs`: `a_connection_that_stops_sending_is_closed_without_an_answer` |
| `test_without_a_list_the_page_is_on_this_computer_only_and_closes_a_network_peer` | `quiet_server.rs`: `a_stranger_is_closed_unread_and_who_is_listed_does_not_count_as_this_computer`, `only_this_computer_and_those_listed_get_in` |
| `test_a_listed_computer_gets_the_whole_page_at_this_computer_s_address` | book: page |
| `test_a_listed_computer_is_still_held_to_the_page_s_own_names` | book: page |
| `test_every_other_name_is_refused_with_a_list` | book: page |
| `test_an_origin_that_is_not_the_page_its_host_names_is_refused_with_a_list` | book: page |
| `test_a_computer_not_listed_is_closed_without_an_answer` | `quiet_server.rs`: `only_this_computer_and_those_listed_get_in`, by its decision alone |
| `test_start_says_who_else_the_page_is_for` | `pages.rs`: `start_says_where_the_page_is_and_who_else_it_is_for` |
| `test_no_other_site_can_use_a_control` | book: page |
| `test_a_listed_computer_can_use_no_control_but_everything_else` | book: page |
| `test_no_header_makes_a_listed_computer_this_one` | book: page |
| `test_a_wrong_control_message_is_answered_with_one_sentence_and_does_nothing` | book: page |
| `test_an_owner_that_is_no_plugin_opens_nothing` | book: page |
| `test_an_owner_holding_half_a_letter_is_still_answered` | book: page |
| `test_the_page_here_can_use_each_control` | book: page |
| `test_the_view_says_what_the_page_may_do_here_and_elsewhere` | book: page |
| `test_once_shutting_down_nothing_more_is_taken_and_the_view_says_so` | book: page |
| `test_a_server_with_no_controls_has_none_of_this` | book: page |

## tests/test_web_answers.py

| Test | Where |
|---|---|
| `test_the_cases_cover_the_answers_the_page_meets` | `leafpeek/tests/run.rs`: `the_page_s_server_answers_each_of_the_cases_shared_with_the_web_library` |
| `test_the_server_answers_each_case_exactly` | the same, with the file itself and the whole program; book: page has each kind of answer |

## tests/test_port_in_use.py

| Test | Where |
|---|---|
| `test_a_program_on_all_addresses_of_the_port_stops_a_start` | `pages.rs`: `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_a_program_on_this_computer_s_own_address_stops_a_start_on_all_addresses` | `pages.rs`: `a_port_that_another_program_serves_is_refused_for_every_address_too` |
| `test_a_start_on_all_addresses_also_asks_the_network_address` | `quiet_server.rs`: `a_served_port_is_looked_for_at_every_address_that_the_server_would_have` |
| `test_a_port_that_is_only_closing_is_used_again_at_once` | `pages.rs`: `it_answers_from_start_to_stop_and_gives_the_port_back` |
| `test_what_counts_as_served` | `port.rs`: the same name |
| `test_no_connection_is_tried_where_it_says_nothing` | `port.rs`: `a_served_port_is_not_looked_for_where_that_says_nothing` |
| `test_a_leafpeek_server_that_is_asked_ends_that_connection_at_once` | `pages.rs`: `a_connection_that_ends_without_a_question_is_over_at_once` |

## tests/test_logs.py

| Test | Where |
|---|---|
| `test_a_line_starts_with_the_local_time_and_its_offset_then_the_level_and_the_part` | book: log line, log file |
| `test_a_plain_log_has_only_the_time_and_the_text` | book: log line, log file |
| `test_a_closed_log_is_never_opened_again` | book: log line, log file |
| `test_a_traceback_follows_on_the_lines_after` | book: log line, log file |
| `test_a_long_line_is_cut_and_says_so_and_a_message_is_one_line` | book: log line, log file |
| `test_the_home_folder_is_written_as_a_tilde` | book: shown, log line |
| `test_a_full_log_moves_to_older_files_and_the_oldest_beyond_those_kept_is_deleted` | book: log line, log file |
| `test_older_files_beyond_a_lowered_number_kept_are_deleted` | book: log line, log file |
| `test_with_no_older_files_kept_the_current_file_is_emptied_when_full` | book: log line, log file |
| `test_a_folder_that_cannot_be_written_is_said_once_and_nothing_raises` | book: log line, log file |
| `test_a_log_whose_folder_becomes_writable_is_written_again_a_minute_later` | book: log line, log file |
| `test_when_a_new_file_cannot_be_begun_lines_go_on_up_to_twice_the_size_then_are_dropped` | book: log line, log file |
| `test_a_disk_that_fails_while_writing_never_raises` | book: log line, log file; `rust/telling/tests/logs.rs`: `a_log_that_failed_is_opened_again_a_minute_later` |
| `test_the_sizes_are_the_declared_defaults_where_the_values_have_none` | `rust/host/tests/threads.rs`: `the_logs_sizes_come_from_the_settings_here_and_from_the_program_elsewhere` |
| `test_the_core_s_log_starts_with_what_runs_and_keeps_warnings_until_the_host_stops` | `rust/telling/tests/logs.rs`: `a_record_goes_to_each_attached_log_from_information_on_and_warnings_are_printed`; book: started; the first and last lines of a host's own log: book host-loop, evenings, such as "a plugin plays" |
| `test_a_line_logged_before_the_start_is_printed_at_once_and_follows_the_first_lines` | `rust/telling/tests/logs.rs`: `a_record_goes_to_each_attached_log_from_information_on_and_warnings_are_printed`; book: started; in the program's own log: `rust/leafpeek/tests/run.rs`: `collected_data_goes_to_the_data_folder_of_the_settings_and_a_setting_sent_before_shut_down_is_saved` |
| `test_the_sizes_come_from_core_yaml_on_the_player_s_computer_and_from_the_arguments_elsewhere` | `rust/host/tests/threads.rs`: `the_logs_sizes_come_from_the_settings_here_and_from_the_program_elsewhere` |
| `test_with_another_data_folder_the_logs_are_in_its_logs_folder` | `rust/leafpeek/tests/run.rs`: `collected_data_goes_to_the_data_folder_of_the_settings_and_a_setting_sent_before_shut_down_is_saved` |
| `test_an_error_nothing_caught_in_a_thread_or_the_main_program_reaches_the_core_s_log` | `rust/leafpeek/tests/breaks.rs`: `a_break_is_in_the_log_with_its_place_and_without_its_words_and_one_of_the_main_loop_ends_leafpeek_in_order` |
| `test_no_log_keeps_other_players_names_shop_titles_or_chat` | `rust/leafpeek/tests/names_in_logs.rs`: `no_log_keeps_other_players_names_shop_titles_or_chat`. Its engine is a stand-in that gives the names out, so it does not ask what the real engine logs. `the_overlay_s_log_keeps_no_names_shop_titles_or_chat` there searches the overlay's own log |
| `test_the_game_s_window_found_and_lost_and_its_picture_s_size_are_each_one_line` | book host-loop, evenings "a plugin plays" (found, and the size) and "notices" (lost) |
| `test_what_open_logs_shows_for_a_host_here_and_for_a_core_elsewhere` | book: place |
| `test_a_name_that_is_not_a_plain_one_never_names_a_file` | book: place |
| `test_an_overlay_without_a_core_writes_overlay_log_in_its_data_folder` | `rust/leafpeek/tests/overlay.rs`: `it_draws_what_comes_on_standard_input_and_says_what_is_clicked`, and `the_player_closes_the_overlay_and_its_output_holds_its_messages_alone` for a warning. A warning from another thread is not asked by itself: there is one log for the program, whatever thread writes to it |
| `test_a_logs_folder_that_cannot_be_written_is_said_once_on_standard_error_in_a_program_of_its_own` | `rust/leafpeek/tests/run.rs`: `a_logs_folder_that_cannot_be_written_is_said_once_and_stops_nothing` |
| `test_when_a_later_renaming_fails_the_full_file_is_put_back_and_no_line_is_lost` | book: log line, log file |
| `test_a_half_moved_file_is_moved_first_and_never_written_over` | book: log line, log file |
| `test_the_first_line_describes_the_system_as_the_platform_layer_does_and_reads_as_before_on_a_mac` | book: started, without Python's version, which Rust does not name |

No test in Python: a log's file stays open between two lines, so another program that wants it for itself is refused and no line is lost. `rust/telling/tests/logs.rs`: `another_program_that_wants_a_log_for_itself_costs_no_line`, `a_full_log_moves_on_where_no_open_file_can_be_moved`, `a_log_whose_older_file_is_held_writes_on_in_the_full_one`; on Windows itself `on_windows_no_line_is_lost_to_another_program`, and in `rust/files/tests/held.rs` `a_file_that_is_open_here_is_kept_from_others`.

## tests/test_readings_file.py

| Test | Where |
|---|---|
| `test_the_fields_are_in_order_with_the_level_and_its_area` | book: readings |
| `test_what_nobody_needed_counts_neither_as_read_nor_as_unread` | book: readings |
| `test_other_players_words_are_withheld` | book: readings |
| `test_a_field_nothing_was_read_for_stays_empty` | book: readings |
| `test_what_the_plugins_say_comes_last_with_its_age` | book: readings |
| `test_nothing_that_a_plugin_made_up_gets_into_a_report` | book: readings |
| `test_the_largest_report_of_a_plugin_is_small` | book: readings |
| `test_every_reason_of_the_market_analyzer_is_known_to_the_report_and_no_other` | book: readings |

## tests/test_now.py

| Test | Where |
|---|---|
| `test_the_words` | book: now, sentences |
| `test_the_words_about_the_ui_size_are_for_leafpeek_s_own_reader_alone` | book: sentences, which has every code; the words themselves are read from the same file as Python's |
| `test_every_code_that_a_built_in_reader_declares_has_a_sentence_here` | book: sentences, which has every code; the words themselves are read from the same file as Python's |
| `test_no_short_form_is_longer_than_the_overlay_has_room_for` | book: sentences, which has every code; the words themselves are read from the same file as Python's |
| `test_the_panels_are_called_as_the_web_library_calls_them` | book: sentences, which has every code; the words themselves are read from the same file as Python's |
| `test_what_is_read_is_said_of_the_panels_that_can_tell` | book: now, sentences |
| `test_an_item_without_stats_is_not_said_to_have_them` | book: now, sentences |
| `test_a_small_minimap_that_shows_no_name_is_no_fault` | book: now, sentences |
| `test_a_panel_that_is_not_open_has_no_entry` | book: now, sentences |
| `test_nothing_is_said_to_be_read_beside_a_part_that_does_not` | book: now, sentences |
| `test_a_box_of_which_nothing_reads_has_an_entry_though_its_panel_has_no_place` | book: now, sentences |
| `test_a_box_that_is_open_has_an_entry_from_the_first_picture_and_one_that_may_be_open_has_none` | book: now, sentences |
| `test_the_values_of_an_identity_check_say_nothing` | book: now, sentences |
| `test_the_hovered_item_comes_before_the_worn_one_and_what_can_be_done_first` | book: now, sentences |
| `test_a_sentence_comes_once_it_has_held_and_goes_at_once` | book: now, sentences |
| `test_no_sentence_comes_while_the_fault_changes_with_every_picture` | book: now, sentences |
| `test_one_sentence_stays_while_another_comes_and_goes` | book: now, sentences |
| `test_what_always_fails_is_said_though_something_else_fails_in_every_second_picture` | book: now, sentences |
| `test_covered_rows_are_said_only_where_some_stay_covered_and_the_same_whichever_they_are` | book: now, sentences |
| `test_a_fault_beside_covered_rows_is_said_as_soon_as_ever` | book: now, sentences |
| `test_a_line_without_a_name_is_said_though_it_is_another_line_each_time` | book: now, sentences |
| `test_a_fault_with_another_reason_each_time_is_not_said_with_either` | book: now, sentences |
| `test_what_reads_of_the_stats_meanwhile_changes_nothing` | book: now, sentences |
| `test_the_same_fault_of_the_worn_item_is_another_one` | book: now, sentences |
| `test_nothing_stays_when_the_pictures_stop_or_the_clock_goes_back` | book: now, sentences |
| `test_one_picture_that_could_not_be_taken_takes_nothing_back` | book: now, sentences |
| `test_what_a_picture_after_a_missed_one_reads_is_not_said` | book: now, sentences |
| `test_after_a_time_without_pictures_all_begins_anew` | book: now, sentences |
| `test_after_a_minimised_game_all_begins_anew_however_short_it_was` | book: now, sentences |
| `test_the_engine_says_whether_it_no_longer_reads` | The engine's |
| `test_it_is_told_while_what_was_said_before_a_missed_picture_still_holds` | book: now, sentences |
| `test_an_answer_whose_values_are_of_a_newer_picture_takes_nothing_back` | book: now, sentences |
| `test_the_same_picture_asked_twice_counts_once` | book: now, sentences |
| `test_a_code_without_words_from_a_reader_of_others` | book: now, sentences |
| `test_several_parts_without_words_are_one_sentence_and_a_long_title_is_cut` | book: now, sentences |
| `test_leafpeek_s_words_are_for_its_own_readers_alone` | book: now, sentences |
| `test_a_sentence_names_the_plugins_that_tell_all_of_it_now` | book: now, sentences |
| `test_a_sentence_of_several_reasons_is_told_only_where_each_of_them_is` | book: now, sentences |
| `test_a_part_that_is_marked_tells_only_of_itself` | book: now, sentences |
| `test_two_rows_of_a_shop_with_one_code_are_told_each_by_itself` | book: now, sentences |
| `test_no_plugin_speaks_for_the_worn_item` | book: now, sentences |
| `test_a_plugin_marks_the_part_of_its_panel_that_tells_it` | book `ground.jsonl`, f:plugin explains; from a plugin to the view: book host-loop, evening "what does not read now" |
| `test_a_mark_sends_the_facts_by_which_a_sentence_tells_parts_apart_and_no_others` | `rust/dev/tests/repository/copies.rs`: `a_mark_sends_the_facts_by_which_a_sentence_tells_parts_apart_and_no_others` |
| `test_an_older_host_draws_a_marked_part_as_before` | book `ground.jsonl`, f:plugin explains: the mark stands beside the panel, in a key of its own, and the part is sent as without it |
| `test_only_a_part_of_the_panel_can_tell_it` | None, because it cannot be written: `Drawn::explains` takes a part, and only the panel's list holds what it gives. A mark of what is no part, sent by another program: f:check_explains |
| `test_buttons_in_a_marked_part_work` | `rust/plugin/tests/marked.rs`: `a_button_in_a_marked_part_works` |
| `test_a_drawing_that_fails_tells_nothing` | `rust/plugin/tests/marked.rs`: `a_drawing_that_fails_tells_nothing` |
| `test_the_host_refuses_a_mark_that_is_wrong_and_never_quotes_it` | book `ground.jsonl`, f:check_explains, with the text of each refusal |
| `test_the_view_has_it_while_pictures_come_and_names_only_plugins_that_run` | book host-loop, evening "what does not read now" |
| `test_the_view_says_that_the_last_picture_could_not_be_taken` | book host-loop, evening "what does not read now" |
| `test_the_view_names_the_plugin_that_tells_it_in_what_it_draws_now` | book host-loop, evening "what does not read now" |
| `test_nothing_read_from_the_game_is_in_it` | None, because it cannot happen: `telling::now::Values` is told only whether a seller or an item was read, and a fact of an unread part is a whole number or a word that stands in the code (`types::readings::Fact`) |

## tests/test_item_icons_fetching.py

| Test | Where |
|---|---|
| `test_a_good_picture_keeps_what_can_be_seen_and_nothing_else` | book: picture |
| `test_a_picture_without_opacity_and_one_with_a_see_through_colour` | book: picture |
| `test_a_bad_file_is_refused` | book: picture |
| `test_a_file_that_unpacks_to_much_more_is_not_unpacked` | book: picture |
| `test_the_address_is_osms_s_and_no_other` | book: icon address |
| `test_an_icon_is_fetched_kept_and_given_out` | `item_icons/tests.rs`: `an_icon_is_fetched_kept_and_given_out` |
| `test_the_request_holds_nothing_of_the_player` | `rust/mac-dev/src/web.rs` on a Mac: the same name |
| `test_no_thread_starts_before_an_icon_is_asked_for` | `item_icons/tests.rs`: `an_icon_is_fetched_kept_and_given_out` |
| `test_an_item_that_is_not_in_the_table_causes_no_request` | `item_icons/tests.rs`: `an_icon_is_fetched_kept_and_given_out` |
| `test_a_redirect_is_not_followed` | `item_icons/tests.rs`: `what_an_answer_is_worth`; `rust/mac-dev/src/web.rs` on a Mac: `a_redirect_is_the_answer_and_is_not_followed` |
| `test_a_bad_answer_is_neither_kept_nor_given_out_nor_asked_for_again` | `item_icons/tests.rs`: `a_bad_picture_is_neither_kept_nor_asked_for_again` |
| `test_the_size_is_limited_also_when_the_server_does_not_say_it` | `item_icons/tests.rs`: `what_an_answer_is_worth`; `rust/mac-dev/src/web.rs` on a Mac: `what_is_too_large_is_left_without_waiting_for_the_rest` |
| `test_a_file_that_is_too_large_is_left_without_waiting_for_the_rest` | `rust/mac-dev/src/web.rs` on a Mac: `what_is_too_large_is_left_without_waiting_for_the_rest` |
| `test_an_answer_that_goes_on_past_the_time_limit_is_given_up` | `rust/mac-dev/src/web.rs` on a Mac: `silence_and_a_slow_answer_are_given_up`, `the_limits_are_those_that_are_written` |
| `test_a_server_that_never_answers_is_given_up` | `item_icons/tests.rs`: `a_download_that_hangs_is_given_up_at_its_limit_and_stops_nobody` |
| `test_a_connection_that_ends_early_is_tried_again` | `item_icons/tests.rs`: `what_an_answer_is_worth` |
| `test_whatever_a_server_sends_the_downloads_go_on` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_a_download_ends_within_its_limit_however_slowly_the_other_side_goes_on` | `rust/mac-dev/src/web.rs` on a Mac: `silence_and_a_slow_answer_are_given_up`, `the_limits_are_those_that_are_written` |
| `test_a_silence_is_cut_off_at_the_limit_of_the_whole_download` | `rust/mac-dev/src/web.rs` on a Mac: `silence_and_a_slow_answer_are_given_up`, `the_limits_are_those_that_are_written` |
| `test_the_certificate_exchange_gets_only_what_is_left` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_a_slow_answer_does_not_stop_the_others` | `item_icons/tests.rs`: `a_download_that_hangs_is_given_up_at_its_limit_and_stops_nobody` |
| `test_a_name_that_is_slow_to_look_up_does_not_stop_the_others` | `item_icons/tests.rs`: `a_download_that_hangs_is_given_up_at_its_limit_and_stops_nobody` |
| `test_a_look_up_that_hangs_is_left_after_the_limit_by_the_real_clock` | `item_icons/tests.rs`: `the_limit_of_a_download_ends_the_wait` |
| `test_a_picture_that_comes_after_the_limit_is_not_used` | `item_icons/tests.rs`: `a_download_that_hangs_is_given_up_at_its_limit_and_stops_nobody` |
| `test_every_address_of_a_name_is_tried_within_the_limit` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_closing_ends_a_download_at_the_next_thing_that_arrives` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_over_https_a_picture_comes_and_a_slow_one_is_given_up` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_certificates_are_checked` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_at_most_two_downloads_at_once` | `item_icons/tests.rs`: `at_most_two_downloads_at_once_and_each_is_asked_for_once` |
| `test_each_is_asked_for_once_however_often_it_is_wanted` | `item_icons/tests.rs`: `at_most_two_downloads_at_once_and_each_is_asked_for_once` |
| `test_after_a_failure_it_waits_a_minute_then_two_and_never_more_than_an_hour` | `item_icons/tests.rs`: the same name |
| `test_the_pause_is_a_wait_of_its_own_length` | `item_icons/tests.rs`: `during_a_pause_the_wait_is_as_long_as_what_is_left_of_it` |
| `test_the_real_clock_waits_for_a_change_or_the_time` | `item_icons/tests.rs`: `a_wait_ends_with_its_time`; a change ends one: `closing_ends_the_threads_during_a_pause` |
| `test_two_that_fail_together_pause_once` | `item_icons/tests.rs`: the same name |
| `test_an_item_without_an_icon_is_never_asked_for_again_and_others_go_on` | `item_icons/tests.rs`: `an_item_without_an_icon_is_no_failure_and_never_asked_for_again` |
| `test_the_log_holds_nothing_the_server_sent` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_a_proxy_s_text_does_not_reach_the_log` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_the_log_names_the_kind_of_error_alone` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_the_log_says_why_a_certificate_is_not_accepted` | The system's way over https, which fulfils `Web`: its limits and refusals are written at the trait |
| `test_a_kept_icon_is_shown_after_a_restart_with_no_request_and_while_the_network_hangs` | `item_icons/tests.rs`: `a_kept_icon_is_shown_after_a_restart_with_no_request` |
| `test_a_kept_icon_is_shown_during_a_pause` | `item_icons/tests.rs`: the same name |
| `test_an_old_icon_is_shown_at_once_and_asked_for_once` | `item_icons/tests.rs`: the same name |
| `test_an_old_icon_stays_when_the_site_has_none_any_more` | `item_icons/tests.rs`: the same name |
| `test_a_damaged_kept_file_is_fetched_again` | `item_icons/tests.rs`: the same name |
| `test_what_a_crash_left_half_written_is_removed_and_nothing_else` | `item_icons/tests.rs`: the same name |
| `test_two_on_one_folder_leave_one_whole_file` | `item_icons/tests.rs`: `two_leafpeeks_that_store_one_icon_at_once_leave_one_whole_file` |
| `test_a_file_another_leafpeek_has_open_is_left_and_the_icon_used_from_memory` | `item_icons/tests.rs`: `an_icon_that_another_leafpeek_holds_stays_and_nothing_is_said` |
| `test_a_folder_that_cannot_be_written_is_said_once_and_icons_stay_in_memory` | `item_icons/tests.rs`: the same name |
| `test_off_empties_the_queue_at_once_and_on_again_icons_come` | `item_icons/tests.rs`: the same name |
| `test_turning_off_and_on_does_not_shorten_a_pause` | `item_icons/tests.rs`: `turning_off_and_on_does_not_end_a_pause` |
| `test_nothing_waits_for_a_download` | `item_icons/tests.rs`: every call is made while downloads hang in `at_most_two_downloads_at_once_and_each_is_asked_for_once` and `off_empties_the_queue_at_once_and_on_again_icons_come` |
| `test_the_threads_end_during_a_pause` | `item_icons/tests.rs`: `closing_ends_the_threads_during_a_pause`, `closing_ends_the_threads_while_a_download_hangs` |
| `test_a_port_nobody_listens_on_is_a_failure_like_another` | `item_icons/tests.rs`: `two_that_fail_together_pause_once` |
| `test_opencv_never_sees_a_file_that_the_check_refuses` | Not needed: there is one reader of pictures, and it is the check |

## Planted faults

The way of `tools/rust_faults.py` over `rust/server` and `rust/telling`, asked of `server.jsonl` alone: 855 faults, 42 refused by the compiler, 527 noticed, 85 not noticed, 201 at places that the book does not come to. That was before the last 134 cases, which were written for what was not noticed; it has not been run again since.

- **Not come to:** threads, sockets, time limits, the keys' file and the icons' queue. Those have the Rust tests above, over which no faults were planted.
- **Not noticed, and nothing to notice:** the room set aside for a text, a check that another one makes as well (an icon's address is looked up among those that are here), a line's limit that is checked again behind the reading, and a date's division that differs only in years that no log will see.
