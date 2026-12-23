"""What each button of the settings window opens, with the core here (`leafpeek run`) or elsewhere (`leafpeek overlay`)."""

from __future__ import annotations

import pytest

import leafpeek
from leafpeek.desktop import Target
from leafpeek.engine.inputs import PushInput
from leafpeek.host.targets import ISSUES, LocalTargets, RemoteTargets

SETTINGS_SENTENCE = "The settings are on the computer that runs LeafPeek's core."
LOGS_SENTENCE = "The logs are on the computer that runs LeafPeek's core."


@pytest.fixture
def host(tmp_path):
    return leafpeek.Host(PushInput(), tmp_path / "data", settings_folder=tmp_path / "settings", local=True)


def test_the_host_gives_each_owner_s_settings_file(host, tmp_path):
    assert host.settings_file("core") == tmp_path / "settings" / "core.yaml"
    assert host.settings_file("debugger") == tmp_path / "settings" / "plugins" / "debugger.yaml"
    with pytest.raises(KeyError):
        host.settings_file("nobody")


def test_locally_configure_edits_the_owner_s_settings_file(host, tmp_path):
    targets = LocalTargets(host)
    assert targets.local
    core = targets.where("configure", "core")
    assert core.kind == "edit" and core.where == str(tmp_path / "settings" / "core.yaml")
    plugin = targets.where("configure", "debugger")
    assert plugin == Target("edit", str(tmp_path / "settings" / "plugins" / "debugger.yaml"), plugin.missing)
    assert plugin.missing.endswith("debugger.yaml does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot")


def test_locally_open_logs_shows_the_log_or_its_folder_until_it_exists(host, tmp_path):
    targets = LocalTargets(host)
    assert targets.where("logs", "core") == Target("folder", str(tmp_path / "data" / "logs"))
    assert targets.where("logs", "debugger") == Target("folder", str(tmp_path / "data" / "logs"))  # the logs part's answer: the logs folder
    (tmp_path / "data" / "logs" / "plugins").mkdir(parents=True)
    (tmp_path / "data" / "logs" / "core.log").write_text("", encoding="utf-8")
    (tmp_path / "data" / "logs" / "plugins" / "debugger.log").write_text("", encoding="utf-8")
    assert targets.where("logs", "core") == Target("show", str(tmp_path / "data" / "logs" / "core.log"))
    assert targets.where("logs", "debugger") == Target("show", str(tmp_path / "data" / "logs" / "plugins" / "debugger.log"))


def test_locally_view_screenshots_opens_the_recordings_folder_made_if_needed(host, tmp_path):
    assert LocalTargets(host).where("screenshots", "core") == Target("folder", str(tmp_path / "data" / "recordings"), make=True)


@pytest.mark.parametrize("owner", ["core", "debugger"])
def test_report_issue_opens_leafpeek_s_issues_from_anywhere(host, owner):
    assert ISSUES == "https://github.com/brocef/LeafPeek/issues"
    assert LocalTargets(host).where("report", owner) == RemoteTargets().where("report", owner) == Target("web", ISSUES)


def test_remotely_only_report_issue_opens_anything_and_no_answer_holds_a_path(host, tmp_path):
    targets = RemoteTargets()
    assert not targets.local
    for owner in ("core", "debugger"):
        assert targets.where("configure", owner) == SETTINGS_SENTENCE
        assert targets.where("logs", owner) == LOGS_SENTENCE
        assert targets.where("screenshots", owner) == "The captures are on the computer that runs LeafPeek's core."
        for what in ("configure", "logs", "screenshots"):
            answer = targets.where(what, owner)
            assert isinstance(answer, str) and "/" not in answer and str(tmp_path) not in answer


def test_the_web_page_opens_at_the_address_it_is_served_at_and_is_unknown_elsewhere(host):
    assert LocalTargets(host, "http://127.0.0.1:9000").where("page", "core") == Target("web", "http://127.0.0.1:9000")
    assert LocalTargets(host).page == RemoteTargets().page == ""
    for targets in (LocalTargets(host), RemoteTargets()):
        assert targets.where("page", "core") == "LeafPeek's web page is not on this computer."


def test_an_unknown_button_is_a_mistake(host):
    with pytest.raises(ValueError):
        LocalTargets(host).where("delete", "core")
    with pytest.raises(ValueError):
        RemoteTargets().where("delete", "core")
