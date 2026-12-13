"""Display scaling on Windows (spec decision 3): the process is made per-monitor-v2 aware only by LeafPeek's own commands.

These run on any computer: the setter is a fake, so no test here reaches a Windows system call."""

from __future__ import annotations

import logging

from leafpeek import platform
from leafpeek.platform.win import dpi


class Setter:
    def __init__(self, result=True, error=None):
        self.calls, self.result, self.error = 0, result, error

    def __call__(self):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def test_on_a_mac_prepare_process_touches_nothing():
    setter = Setter()
    platform.prepare_process("Darwin", setter=setter)
    platform.prepare_process("Linux", setter=setter)
    assert setter.calls == 0


def test_on_windows_prepare_process_sets_the_awareness_once():
    setter = Setter()
    platform.prepare_process("Windows", setter=setter)
    assert setter.calls == 1


def test_a_failing_setter_is_not_an_error_and_is_logged_once_at_debug_level(caplog, monkeypatch):
    monkeypatch.setattr(dpi, "_told", [False])
    with caplog.at_level(logging.DEBUG, logger="leafpeek"):
        assert dpi.set_process_awareness(Setter(result=False)) is False
        assert dpi.set_process_awareness(Setter(error=OSError("access denied"))) is False
    told = [r for r in caplog.records if "scaling" in r.getMessage()]
    assert len(told) == 1 and told[0].levelno == logging.DEBUG


class ThreadSetter:
    """A stand-in for SetThreadDpiAwarenessContext: answers the previous setting, or 0 when Windows refuses."""

    def __init__(self, refuse_set=False, refuse_restore=False):
        self.calls, self.refuse_set, self.refuse_restore = [], refuse_set, refuse_restore

    def __call__(self, context):
        self.calls.append(context)
        if len(self.calls) == 1:
            return 0 if self.refuse_set else 17  # 17: the thread's previous setting
        return 0 if self.refuse_restore else -4


def test_measuring_in_physical_pixels_sets_the_thread_and_puts_it_back():
    setter = ThreadSetter()
    with dpi.physical_pixels(setter):
        pass
    assert setter.calls == [-4, 17]


def test_when_windows_refuses_physical_pixels_nothing_is_measured():
    # Review round 1, fix 7: a refused setting must not give sizes in other units.
    setter, measured = ThreadSetter(refuse_set=True), []
    try:
        with dpi.physical_pixels(setter):
            measured.append(True)
    except OSError as error:
        assert "physical pixels" in str(error)
    else:
        raise AssertionError("no OSError")
    assert measured == [] and setter.calls == [-4]


def test_a_setting_that_cannot_be_put_back_is_logged_once(caplog, monkeypatch):
    monkeypatch.setattr(dpi, "_told_restore", [False])
    with caplog.at_level(logging.WARNING, logger="leafpeek"):
        for _ in range(2):
            with dpi.physical_pixels(ThreadSetter(refuse_restore=True)):
                pass
    assert len([r for r in caplog.records if "put back" in r.getMessage()]) == 1


def test_the_cli_prepares_the_process_before_anything_else(monkeypatch):
    from leafpeek import cli

    calls = []
    monkeypatch.setattr(platform, "prepare_process", lambda *a, **k: calls.append("prepared"))
    assert cli.main([]) == 0
    assert calls == ["prepared"]
