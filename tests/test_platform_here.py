"""Naming the computer this runs on as a collection task names it (docs/recordings.md, "Collection tasks")."""

from __future__ import annotations

from leafpeek.platform import here


def test_here_names_mac_and_windows_and_nothing_else():
    assert here("Darwin") == "mac" and here("Windows") == "windows" and here("Linux") is None


def test_here_asks_the_operating_system_when_not_told(monkeypatch):
    import leafpeek.platform

    monkeypatch.setattr(leafpeek.platform._platform, "system", lambda: "Windows")
    assert here() == "windows"
