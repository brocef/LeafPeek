from __future__ import annotations

import sys

from leafpeek.plugin import Plugin, Row

sys.stderr.write("hello\n")
sys.stderr.flush()
sys.stderr.buffer.write(b"not \xff\xfe UTF-8\n")
sys.stderr.buffer.flush()
sys.stderr.write("y" * 10_000 + "\n")
sys.stderr.flush()
plugin = Plugin()
plugin.draw(lambda state: [Row("still talking")])
plugin.run()
