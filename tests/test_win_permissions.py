"""What the user must allow for capture on Windows (spec decision 4). The check of Windows itself is replaced, so these run on
any computer; the last test asks the real Windows."""

from __future__ import annotations

import sys

import pytest

from leafpeek.platform.win.permissions import WinPermissions


def test_nothing_is_missing_where_windows_can_capture():
    assert WinPermissions(supported=lambda: True).missing() is None


def test_an_older_windows_is_told_which_version_it_needs():
    assert "Windows 10 version 2004" in WinPermissions(supported=lambda: False).missing()


def test_a_windows_without_the_capture_classes_is_told_the_same():
    def absent():
        raise ImportError("no module named winrt.windows.graphics.capture")

    assert "Windows 10 version 2004" in WinPermissions(supported=absent).missing()


def test_request_does_nothing():
    assert WinPermissions(supported=lambda: True).request() is None


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_this_windows_can_capture():
    assert WinPermissions().missing() is None
