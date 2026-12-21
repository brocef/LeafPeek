"""`leafpeek overlay --app`: the overlay on the game's computer drawing what `browser-app` on another computer reads (the home
overlay item). Servers are real `web_page` servers, or small ones of this file, at 127.0.0.1 on a port the system picks; every
wait is on an event, with a time limit that fails."""

from __future__ import annotations

import pytest

from leafpeek.tools.overlay_sources import app_address

# Step 1: the address (spec D1, criterion 1)


@pytest.mark.parametrize("text, expected", [
    ("192.168.1.20", ("192.168.1.20", 8770)),
    ("192.168.1.20:8770", ("192.168.1.20", 8770)),
    ("http://192.168.1.20:8770/", ("192.168.1.20", 8770)),
    ("HTTP://192.168.1.20:8770", ("192.168.1.20", 8770)),
    (" 10.0.0.5:8771 ", ("10.0.0.5", 8771)),
    ("127.0.0.1:9000", ("127.0.0.1", 9000)),
    ("localhost", ("127.0.0.1", 8770)),
    ("LOCALHOST:8770", ("127.0.0.1", 8770)),
])
def test_an_address_browser_app_printed_is_taken(text, expected):
    assert app_address(text) == expected


NAME = "is not a number address"
NOT_HOME = "is not this computer (127.0.0.1) or an address on a home network"
IPV6 = "is an IPv6 address"
HTTPS = "uses https://"
PORT = "has no usable port"
MORE = "holds more than an address"


@pytest.mark.parametrize("text, why", [
    ("pc.local:8770", NAME), ("", NAME), ("192.168.1", NAME),
    ("8.8.8.8", NOT_HOME), ("127.0.0.2", NOT_HOME),
    ("[::1]:8770", IPV6), ("fe80::1", IPV6),
    ("https://192.168.1.20:8770", HTTPS),
    ("192.168.1.20:0", PORT), ("192.168.1.20:70000", PORT), ("192.168.1.20:80a", PORT), ("192.168.1.20:", PORT),
    ("192.168.1.20:٨٧٧٠", PORT),  # digits, but not ASCII ones
    ("http://192.168.1.20:8770/#/settings", MORE), ("192.168.1.20/view", MORE), ("user@192.168.1.20", MORE),
])
def test_any_other_address_is_refused_with_one_line_saying_why(text, why):
    with pytest.raises(ValueError) as refused:
        app_address(text)
    line = str(refused.value)
    assert line.startswith(f"leafpeek overlay cannot start: --app {text} ") and why in line and "\n" not in line
