# Implement, round 2

The findings of the code review of a4c152d7. All six were accepted. Each test named here was seen failing with its rule broken.

## Findings

1. **A plugin turned off by a click just before LeafPeek stops.** The new behaviour stays: the plugin is ended, and LeafPeek takes 2 to 3 seconds to stop in that case, at most about 8. The spec, the plan, the
   design, the QA plan and the release note said that nothing changes, and now say this.
   - *Test:* `test_a_plugin_turned_off_just_before_the_program_ends_is_still_ended` sends the click through a running `Host`. With main's line the plugin goes on running.
2. **Logging.** Each run has its own level and handlers for Python's root logger. The owner's are away while a plugin's code runs, and back after it, so `force=True` neither removes nor closes them.
   - A plugin's `basicConfig()` now also works where the owner has set up logging; it did nothing there before.
   - *Tests:* `test_each_plugin_has_a_log_level_of_its_own`, `test_a_plugin_that_sets_up_logging_by_force_leaves_the_owner_s_as_it_was`.
3. **`sys.exit(plugin.run())` works.** After the handover, an exit with 0 or nothing means "loaded". It is safe, since a program comes to that line only when its plugin is over. Any other number still ends the run.
   - *Tests:* `test_a_file_may_end_with_an_exit_without_a_fault` (both ways), `test_any_other_exit_after_run_ends_the_run_with_the_number_as_it_was_given`.
4. **Ctrl+C during `stop()`** in a plugin's code, repaired in about ten lines: it is kept until every plugin has saved and the logs are closed, then raised.
   - One that arrives in LeafPeek's own code between two plugins still leaves `stop()` at once.
   - *Test:* `test_ctrl_c_during_the_stop_is_raised_once_every_plugin_has_saved`, in `on_end` and in a click handled by `stop()`.
5. **Exit codes.** `sys.exit(True)` is now 1. Other numbers are written as they were given, and the guide says that a system may keep only a part of a program's. Following each system would have meant asking which one it is.
   - *Test:* a case in `test_an_end_is_told_in_the_same_words_both_ways`, and the second test of finding 3.
6. **Rules that no test held:**
   - the streams after a Ctrl+C: `test_what_was_replaced_is_put_back_also_after_ctrl_c`;
   - messages through JSON: `test_a_message_reaches_the_plugin_as_a_copy_of_its_own`;
   - the engine's pause after an error: `test_the_engine_pauses_after_an_error`;
   - the thread for the lines about a crash: `test_python_does_not_wait_at_its_end_for_the_lines_about_a_crash`.

## Found on the way

`logging.config.dictConfig` in a plugin closes every handler in that Python, LeafPeek's logs too. The guide and the spec now say not to use it. It is not prevented.

## Checks

- `test_plugins.py`, `test_host*.py`, `test_same_python.py`, `test_driven_host.py`, `test_same_drawings.py`, `test_engine.py`, `test_no_fixed_sleeps.py` and `test_os_boundary.py`: 654 passed. The timing tests of
  `test_plugins.py`, in one process: 6 passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- **Pyodide 314.0.8 under Node:** the walk and the four damaged files passed again, with 0 refused calls. Findings 2, 3 and 4 were tried there too, with two small plugins, and hold.
- **Not run:** the full suite, anything on Windows, and the comparison over the owner's kept pictures.
