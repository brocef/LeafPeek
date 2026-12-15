The boundary test (tests/test_os_boundary.py) reports a program of one system only (`open`, `explorer`, `cmd`, ... in
`COMMANDS`) that a call outside leafpeek/platform/ runs, when the command is written at the call or held in a name. The
review of leafpeek.work/2026-12-14-the-boundary-test-finds-system-specific-commands-run-outside-the-platform-layer (round 1,
the adversarial code reviewer) found four more forms it does not read, each giving nothing today:

- a conditional expression at the call: `subprocess.run(["open", p] if mac else ["explorer", p], timeout=5)`;
- text built with `%` or `.format`: `subprocess.run("open %s" % p, shell=True, timeout=5)`,
  `subprocess.run("open {}".format(p), shell=True, timeout=5)`;
- a `:=` written at the call: `subprocess.run((c := ["open", p]), timeout=5)`;
- a dictionary held in a name and then subscripted: `d = {"show": ["open", p]}; subprocess.run(d[k], timeout=5)`.

Read each of these the way the test reads the forms it already knows, with a test for each.

Also recorded by that review, as accepted risks that this item need not change: check-rules (leafpeek/tools/rules.py)
matches `gps` in any capitals, so a Python name spelled `gps` or `GPS` is reported; and an `import mouse` (or another of
the ordinary-named packages) after a colon in prose, such as a comment `Note: import mouse`, is reported.
