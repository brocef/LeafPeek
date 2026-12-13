from __future__ import annotations

import sys

from leafpeek.plugin import Plugin, Row

line = "z" * 999 + "\n"
for number in range(20_000):  # 20 MB
    sys.stderr.write(line)
sys.stderr.flush()
plugin = Plugin()
plugin.draw(lambda state: [Row("loud and done")])
plugin.run()
