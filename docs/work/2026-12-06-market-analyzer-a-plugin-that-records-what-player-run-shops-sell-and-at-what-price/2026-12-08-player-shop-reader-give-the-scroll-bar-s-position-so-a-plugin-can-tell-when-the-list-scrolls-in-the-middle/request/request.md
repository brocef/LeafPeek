From plan review 1 of the deal labels item (2026-12-08). `read_window` (leafpeek/builtin/player_shop.py:183-189) works
out where the scroll bar's thumb is (`at`), but passes on only whether the list is at its start and at its end. In the
middle of a long list, a one-row scroll changes neither, so a plugin can only guess that the list moved by comparing
the rows it read. The deal labels item does that and, when the comparison is ambiguous, draws no remembered label.
Passing on the thumb's position (or how far the list is scrolled) would let plugins notice any scroll directly, and
would let deal labels keep the label under the pointer in more cases.
