# Rust Debugger and Party Quester

The two small plugins: the Debugger, which shows everything that LeafPeek reads, and Party Quester, which counts a party quest's items.

Part of the epic: LeafPeek's core in Rust. Only what Python 0.3 does, no new feature.

## Python that it follows

`leafpeek/plugins/debugger/` and `leafpeek/plugins/party_quester/`

## Done when

- Rust gives Python's answers in a book of evenings for each plugin: messages from the host with their times, and after each the plugin's whole drawing.
- What Party Quester tells of the player and takes in of the party has the same form as in 0.3, since players with 0.3 and 0.4 can be in one party.
- The tool that plants faults in Rust (`tools/rust_faults.py`) has been run over it, and each fault not noticed has a reason.
- A fresh reviewer found nothing that must change first.
- The tests of this part in Python are listed: covered by a case, written again in Rust, or not needed, with the reason.

## Origin

The owner, 27 December 2026: start the migration itself, after the trial of two readers.
