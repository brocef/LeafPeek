# Implement round 4

A second review of round 3 found one case that had spoken before and was silent since: a whole screen of 1920 × 1243 (a 15-inch MacBook Air at "More Space") or 3840 × 2486, the size of a window of 1920 × 1200 with a title bar of 43 rows. Under Default in full screen nothing was said.

- `default_scales` now tries both, the window with its title bar and the full screen, but for windows of 768 tall or less, where Default reads.
- The two can share a scale and differ in place (1920 × 1200 on that screen), so a scale is no longer taken as known without its place.
- `test_a_whole_screen_of_the_size_of_a_window_with_a_title_bar_is_tried_as_both`: all 12 cases fail on round 3. The same test holds UI Size Ideal in such a window below the bound.
- Cost per picture without a readable bar, Mac: 1.1 to 1.3 ms at such sizes, 3.6 ms at 3840 × 2486, 0.6 to 0.7 ms at others.

Still silent, since round 3: 800 × 600 in full screen on 1280 × 768.
