On 2026-12-24 one headless Edge of a full test run was still there 45 minutes after it, with seven programs of its own, and kept its test's profile folder busy (`test_one_reader_takes_the_data_over_from_another_and_no_two_have_them_at_once`). The test had passed. It was the only one of that day's runs.

`tools/browser_reading/chromium.py` starts the browser with `Popen`, and the tests end it with `terminate`, which on Windows ends that one program only. The program left behind was the browser's main one, and its parent was another number, so perhaps Edge had started itself anew and the test ended only the first. That was not looked into while it could be.

To do: find out whether the parent is the program that `start` gave, then end the whole tree, as with a Windows job object that closes with the test. Only programs that the test started, never the person's own Edge. The folders themselves are cleared by `tests/conftest.py` after six hours, but not one that is held.

Also seen: 200 runs of one day left 9 GB there within those six hours, mostly browser profiles. A run that passed could delete its own at once.
