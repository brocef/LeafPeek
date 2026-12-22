A full run on the Windows PC on 2026-12-22 (main at 9e26b97a): 12 failed, 9387 passed, 462 skipped; timing 109 passed, 5 skipped. The same 12 fail at 1d2ed69d, so the merges of 2026-12-22 did not cause them. The Mac's runs do not show them.

As the Windows session read them:
- **a. Seven or so in `test_host.py` and `test_host_process_server.py`** (a web folder that cannot be opened; whatever goes wrong with a page): the test looks for the plain path, but the error's text holds it with every backslash doubled.
- **b. `test_hide.py::test_the_engine_s_errors_are_cleaned…`** wants `leafpeek/engine/loop.py`; Windows writes `leafpeek\engine\loop.py`.
- **c. `test_hide.py::test_the_search_finds_what_a_host_that_does_not_hide_tells`**: the test's pattern matches only `C:\` of a Windows path.
- **d. `test_hide.py::test_a_host_process_tells_its_player_nothing_of_the_computer…`**: what is found is the rest of doubled backslashes, and "11", Windows' release number, which also matches the log's times. No folder was seen getting out, but this test guards privacy: show first whether anything private does get out in the doubled form.
- **e. `test_panel_search_speed.py` and `test_pointer_browser_search.py`** (the owner's browser pictures): one kept picture on that PC is damaged and cannot be read.

**Wanted:** the full run passes on Windows; a real leak, if d shows one, is put right in the product and not in the test; a damaged picture in the data folder is named by the test in a plain sentence, and the others are still checked. The file itself is the owner's and is left alone.
