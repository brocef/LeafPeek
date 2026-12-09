# Plugins: use one name for apps and plugins, and for sessions

- The design and the taxonomy say "app", and the project owner and the new code say "plugin". The taxonomy's "session" is one character in one game window, and the progression tracker's is what the player starts and ends.
  Choose one name for each, everywhere.

## Narrowed 2026-12-09

This item first also asked for automatic recordings to become a setting. That half is done by the configuration item
(2026-12-08-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted):
the core's `record_moments` and `debug_pictures` settings (leafpeek/host/settings.yaml, used in
leafpeek/host/diagnostics.py). Its blocker on that item is removed (that item's spec review 1, finding 12, and plan
step 11).

## Origin

The review of the spec for plugins, 2026-12-03 (findings 7 and 8).

## References

- docs/plugins.md, and design sections 12.3, 12.5, 12.8 and open question 10.
