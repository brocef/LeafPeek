"""The one-line messages for a port a LeafPeek command cannot use (leafpeek/tools/ports.py)."""

from __future__ import annotations

import errno

import pytest

from leafpeek.tools import ports


@pytest.mark.parametrize("port", [0, 8770, 65535])
def test_a_port_from_0_to_65535_is_in_range(port):
    assert ports.out_of_range(port, "LeafPeek cannot show its page", 8770) is None


@pytest.mark.parametrize("port", [70000, 65536, -1])
def test_a_port_out_of_range_is_one_line_naming_it_and_the_default(port):
    line = ports.out_of_range(port, "LeafPeek cannot show its page", 8771)
    assert line is not None and len(line.splitlines()) == 1
    assert str(port) in line and "65535" in line and "--port 8771" in line


def test_a_port_in_use_suggests_the_next_one_up():
    line = ports.in_use(8770, "LeafPeek cannot show its page", OSError(errno.EADDRINUSE, "Address already in use"))
    assert len(line.splitlines()) == 1 and "8770" in line and "Address already in use" in line and "--port 8771" in line


def test_a_port_in_use_at_65535_suggests_the_one_below_never_65536():
    line = ports.in_use(65535, "LeafPeek cannot show its page", OSError(errno.EADDRINUSE, "Address already in use"))
    assert "--port 65534" in line and "65536" not in line
