"""Plays with the overlay and, at the same time, shows the plugins on a web page on this computer: http://127.0.0.1:8770

A small example of a display of your own (docs/displays.md); the page itself is `leafpeek/host/web_page.py`. A real server also needs
accounts, encryption and limits.
"""

from __future__ import annotations

from leafpeek.host.web_page import serve
from leafpeek.tools.run import play

__all__ = ["serve"]

if __name__ == "__main__":
    raise SystemExit(play(started=serve))
