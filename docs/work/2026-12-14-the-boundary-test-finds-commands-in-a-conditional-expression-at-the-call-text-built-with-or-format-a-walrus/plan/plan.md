# Plan: the boundary test finds four more forms of a command, and a comprehension's := may assign

1. Add the cases to `NEW_SITES` and the not-a-site list, and see them fail against main's finder (criteria 1–3).
2. `_command_word`: read `IfExp`, `%`, `.format`, `NamedExpr`, and `Subscript` of a name holding a dictionary (D1).
   `_stands_for` marks a dictionary apart.
3. `_in_scope`: a comprehension's `:=` goes through a new `_may_bind` (D2).
4. Run `tests/test_os_boundary.py`, `check-rules`, `tcw validate`; the full suite on the branch's last code commit.
