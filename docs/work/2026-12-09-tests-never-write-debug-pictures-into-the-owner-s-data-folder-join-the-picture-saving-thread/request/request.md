From plan review 1 of the screenshot-limit item (2026-12-09). `save_picture` (leafpeek/host/diagnostics.py:78-85) saves
on a thread it never joins, and `debug.save` (leafpeek/frames/debug.py:18) works out the data folder on that thread.
If a test ends first, monkeypatch puts LEAFPEEK_DATA back to unset, and the thread writes the test's picture into the
owner's ~/LeafPeekData/debug. Some tests also unset LEAFPEEK_DATA on purpose (tests/test_recording.py:17).
Work out the folder on the calling thread and pass it in. Have every test that triggers `save_picture` join the thread.
Add a session-wide guard that fails any test that writes under the real data folder. The screenshot-limit item's plan
does the first part for its own deleting; this item covers writing, whether or not that item lands first.
