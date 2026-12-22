The host converts rows without a `type` (the form from before UI parts) at the top of a panel. Inside a `section` or a table row's `detail`, such a row passes the host's check but is not converted, so displays show "Needs a newer LeafPeek" in its place.

Reported by the builder of the item icons (2026-12-22), while reading `leafpeek/host/ui_parts.py`; not reproduced by the orchestrator.

Either convert it there too, or refuse it with a sentence that names the place. `docs/plugins.md` says which forms are taken where.
