From review round 2 of the configuration item (2026-12-08). When LeafPeek writes a settings file again, every number is
written with at most 12 significant digits (`_short`, leafpeek/host/settings.py:184-191). So a number the player typed
with more digits is shortened (0.123456789012349 becomes 0.123456789012), and so are values kept under "Not a setting
of this version; kept as it was" (settings.py:210), which the spec says are kept as they were. Shorten only numbers
LeafPeek worked out itself (such as 0.7934999999999999), and write back a value the player typed, or one that is not a
setting of this version, exactly as it was read.
