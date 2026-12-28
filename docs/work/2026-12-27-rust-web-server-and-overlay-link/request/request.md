# Rust web server and overlay link

The local page's server, the overlay's connection with a page in the browser, what the view says is being read, a report's readings, the items' icons, the logs, and what `leafpeek run` keeps by itself.

Part of the epic: LeafPeek's core in Rust. Only what Python 0.3 does, no new feature.

## Python that it follows

In `leafpeek/host/`: `web_page.py`, `quiet_server.py`, `now.py`, `page_link.py`, `readings_file.py`, `item_icons.py`, `logs.py`, `diagnostics.py`

## Done when

- Rust gives Python's answers in a book of cases of its own: requests and messages in, answers out.
- Each rule on who may get in (hosts, origins, proofs, sizes) has a case, also for what is refused.
- A person has reviewed `rust/server/src/page_link.rs` before players get it, as design section 2 asks of `page_link.py`.
- The tool that plants faults in Rust (`tools/rust_faults.py`) has been run over it, and each fault not noticed has a reason.
- A fresh reviewer found nothing that must change first.
- The tests of this part in Python are listed: covered by a case, written again in Rust, or not needed, with the reason.

## Left open here

Fetching an icon over https. Rust has none of its own, and no package for it is approved: the place is a trait, and the way is the owner's decision.

## Origin

The owner, 27 December 2026: start the migration itself, after the trial of two readers.
