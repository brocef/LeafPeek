"""The names LeafPeek's servers answer to (the localhost item, spec D1 and D2), with given strings."""

from __future__ import annotations

import pytest

from leafpeek.host.quiet_server import own_host, own_post

PORT = 8770
REFUSED = [None, "", "localhost", "localhost:8771", "localhost:08770", "localhost.:8770", "app.localhost:8770", "[::1]:8770",
           "127.0.0.1", "elsewhere.example:8770", "localhost:8770 ", "localhost:8770:8770"]


@pytest.mark.parametrize("host", ["127.0.0.1:8770", "localhost:8770", "LocalHost:8770", "LOCALHOST:8770"])
def test_this_computer_s_two_names_with_the_server_s_port_are_its_own(host):
    assert own_host(host, PORT)


@pytest.mark.parametrize("host", REFUSED)
def test_every_other_host_is_refused(host):
    assert not own_host(host, PORT)


@pytest.mark.parametrize("host, origin", [("localhost:8770", "http://localhost:8770"), ("127.0.0.1:8770", "http://127.0.0.1:8770"),
                                          ("LocalHost:8770", "http://localhost:8770")])
def test_a_post_from_the_page_its_own_host_names_is_taken(host, origin):
    assert own_post(host, origin, PORT)


@pytest.mark.parametrize("host", [host for host in REFUSED if host])
def test_a_rebinding_pair_is_refused(host):
    """An Origin that only matches its Host is not enough: the Host must be the server's own too (plan review, finding 1)."""
    assert not own_post(host, "http://" + host, PORT)


@pytest.mark.parametrize("host, origin", [("localhost:8770", "http://127.0.0.1:8770"), ("127.0.0.1:8770", "http://localhost:8770")] +
                         [("localhost:8770", origin) for origin in (None, "null", "localhost:8770", "https://localhost:8770", "HTTP://localhost:8770",
                                                                     "http://localhost:8770/", "http://localhost:8771")])
def test_an_origin_that_is_not_the_page_its_host_names_is_refused(host, origin):
    assert not own_post(host, origin, PORT)
