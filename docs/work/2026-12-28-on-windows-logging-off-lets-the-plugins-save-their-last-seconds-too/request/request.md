# On Windows, logging off lets the plugins save their last seconds too

When the player logs off, Windows ends the plugins' programs before LeafPeek can ask them to save. So what they counted since their regular saving, every 10 seconds, is missing, and the log calls it a crash.

Seen in the owner's trial of 0.4.0 on 28 December 2026, the first real logging off: the session was kept. The Debugger, the Market Analyzer and the Progression Tracker "crashed: stopped with exit code 1073807364" (0x40010004), 0.24 seconds before "LeafPeek shut down". The tracker's file had last been written about 4.5 seconds earlier.

Wanted:

- What a plugin counted until the logging off is saved, or at most a second is missing. To look at first: whether the plugins' programs can hear the logging off themselves, be ended after the host (`SetProcessShutdownParameters`), or hand over what they counted more often.
- The log says that Windows is logging off, and not that a plugin crashed; no plugin is started again then.

## Origin

Step 15 of the trial of 0.4.0, reported by the Windows session. It does not hold 0.4.0 back.

## References

- rust/windows/src/own.rs (`hear_the_end`), rust/windows/src/processes.rs (`ends_soon`), rust/host/src/plugins/running.rs
- docs/design.md, "Logging off and shutting down"
