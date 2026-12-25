# Implement, round 1

Done as planned. Before the change the tests failed: the old reader's thread went on beside the new one; the page had a picture of the old share under way beside one of the new, in all three ways of sending;
without a worker the old loop went on sending beside the new one, or in place of it.

The browser's tests need a Chromium and are skipped without one, except on Windows, where Edge is always there.
