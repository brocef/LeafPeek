# Plugins: the host, the bridge to the core, the debugger and the progression tracker

`leafpeek overlay` counts EXP, mesos and items itself. The project owner wants the overlay to be only a system that plugins draw with, and everything specific to be a plugin that gets its data from the core.

## First plugins

- **Debugger:** shows the monitored values, the boxes around what is read, and anything else about the data the core collects.
- **Progression Tracker:** tracks EXP, mesos and items in sessions. The player starts, pauses and ends sessions with buttons in the overlay, and sees the session's data there, much like now.

## Origin

The project owner's message of 2026-12-03, while trying the overlay.

## References

- docs/design.md sections 12.3 to 12.5 and 16.2, and open question 10. The design says "app" for what the owner calls a plugin.
