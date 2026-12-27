"""The rules scan of Rust source and packages (`leafpeek.tools.rust_rules`, design section 2)."""

from __future__ import annotations

from pathlib import Path

import pytest

from leafpeek import cli
from leafpeek.tools import rules

ROOT = Path(__file__).resolve().parent.parent
LOCKED = '[[package]]\nname = "{0}"\nversion = "1.0.0"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "00"\n'
OWN = '[[package]]\nname = "mine"\nversion = "1.0.0"\n'


@pytest.fixture
def rust(tmp_path):
    """A folder of Rust in which nothing is wrong."""
    (tmp_path / "mine" / "src").mkdir(parents=True)
    (tmp_path / "Cargo.toml").write_text('[workspace]\nmembers = ["mine"]\n\n[workspace.dependencies]\npng = "1"\n', encoding="utf-8")
    (tmp_path / "Cargo.lock").write_text(OWN + LOCKED.format("png"), encoding="utf-8")
    (tmp_path / "approved.toml").write_text('[packages]\npng = "Reads pictures"\n\n[network]\n"mine/src/server.rs" = "Serves the page"\n', encoding="utf-8")
    (tmp_path / "mine" / "Cargo.toml").write_text('[package]\nname = "mine"\n\n[dependencies]\npng.workspace = true\n', encoding="utf-8")
    (tmp_path / "mine" / "src" / "lib.rs").write_text("//! The keyboard, the mouse and what a net is.\n/// Unlike std::net and OpenProcess; /* and */ #[path = \"old.txt\"]\npub fn net(ps: u8) -> u8 { ps }\n", encoding="utf-8")
    (tmp_path / "mine" / "src" / "server.rs").write_text("use std::net::TcpListener;\n", encoding="utf-8")
    return tmp_path


def said(folder: Path) -> list[tuple[str, int, str]]:
    return [(match.path.relative_to(folder).as_posix(), match.line, match.name) for match in rules.scan(folder)]


def add(path: Path, text: str) -> int:
    """Adds this to the file and gives the line it begins on."""
    before = path.read_text(encoding="utf-8")
    path.write_text(before + text, encoding="utf-8")
    return before.count("\n") + 1


def test_the_rust_code_of_this_repository_breaks_no_rule(capsys):
    assert rules.scan(ROOT / "rust") == []
    assert cli.main(["check-rules", str(ROOT / "rust")]) == 0


def test_a_folder_with_nothing_wrong_passes(rust):
    assert said(rust) == []


@pytest.mark.parametrize("line, name", [
    ("unsafe { ReadProcessMemory(game, from, to, size, None) }", "ReadProcessMemory"),
    ("use windows::Win32::System::Threading::OpenProcess;", "OpenProcess"),
    ("mach2::vm::mach_vm_read_overwrite(task, a, b, c, &mut d);", "mach_vm_read_overwrite"),
    ("unsafe { SendInput(&keys, size) };", "SendInput"),
    ("CGEvent::post(tap, Some(&event));", "CGEvent::post"),
    ("let event = CGEvent :: new_keyboard_event(None, 0, true);", "CGEvent::new_keyboard_event"),
    ("PostMessageW(game, WM_KEYDOWN, key, 0);", "PostMessageW"),
    ('let call = GetProcAddress(library, name);', "GetProcAddress"),
    ('core::arch::asm!("syscall");', "asm!"),
    ('Command::new("netstat").arg("-b");', "netstat"),
    ('Command::new("ps").arg("aux");', "ps"),
    ("let stream = TcpStream::connect(place)?;", "TcpStream"),
    ("use std::net::IpAddr;", "std::net"),
    ("use std::os::unix::net::SocketAddr;", "std::os::unix::net"),
    ('unsafe extern "system" { fn close(a: i32); fn socket(a: i32, b: i32, c: i32) -> usize; }', "socket"),
    ("use windows::Win32::Networking::WinSock::{connect};", "WinSock"),
    ('Command::new("curl.exe")', "curl"),
    ('Command::new("/usr/bin/curl")', "curl"),
    ('Command::new(r#"C:\\Windows\\System32\\CURL.EXE"#)', "curl"),
    ('File::open(format!("/proc/{pid}/mem"));', "/proc/{pid}/mem"),
    ("event.post_to_pid(game);", "post_to_pid"),
    ("let quote = '\"'; OpenProcess(); // \"", "OpenProcess"),
    ('let link = "https://example.test"; OpenProcess();', "OpenProcess"),
    ('include!["hidden.txt"];', "hidden.txt"),
    ('include!("../../../outside.rs");', "../../../outside.rs"),
    ('#[path = "../../../outside.rs"] mod outside;', "../../../outside.rs"),
    ('#[cfg_attr(windows, path = r#"hidden.txt"#)] mod hidden;', "hidden.txt"),
    ('include!(concat!(env!("CARGO_MANIFEST_DIR"), "/../../outside.rs"));', "include!"),
    ('include!("hidden.txt");', "hidden.txt"),
    ('#[path = "hidden.txt"] mod hidden;', "hidden.txt"),
])
def test_a_planted_call_is_found_with_its_line(rust, line, name):
    number = add(rust / "mine" / "src" / "lib.rs", line + "\n")
    assert ("mine/src/lib.rs", number, name) in said(rust)
    assert cli.main(["check-rules", str(rust)]) == 1


def test_the_network_is_found_in_a_path_over_several_lines(rust):
    number = add(rust / "mine" / "src" / "lib.rs", "use std::{\n    io,\n    // a; b\n    net::{self, SocketAddr},\n};\n")
    assert said(rust) == [("mine/src/lib.rs", number + 3, "net")]


def test_a_file_that_may_use_the_network_may_still_not_read_memory(rust):
    number = add(rust / "mine" / "src" / "server.rs", "ReadProcessMemory();\n")
    assert said(rust) == [("mine/src/server.rs", number, "ReadProcessMemory")]


@pytest.mark.parametrize("text", ['[dependencies]\n{0} = "1"\n', '[dev-dependencies]\n{0} = "1"\n', '[build-dependencies.{0}]\nversion = "1"\n',
                                  "[target.'cfg(windows)'.dependencies]\n{0} = \"1\"\n", '[workspace.dependencies]\n{0} = "1"\n', '[target.x.build-dependencies]\nother = {{ package = "{0}", version = "1" }}\n'])
def test_a_package_that_is_not_approved_is_found_wherever_it_stands(rust, text):
    (rust / "more").mkdir()
    (rust / "more" / "Cargo.toml").write_text(text.format("enigo"), encoding="utf-8")
    assert [(where, name) for where, _, name in said(rust)] == [("more/Cargo.toml", "enigo")]


@pytest.mark.parametrize("how", ['{ git = "https://example.test/png" }', '{ version = "1", registry = "mine" }', '{ path = "../../elsewhere" }'])
def test_an_approved_name_from_another_place_is_found(rust, how):
    (rust / "more").mkdir()
    (rust / "more" / "Cargo.toml").write_text(f"[dependencies]\npng = {how}\n", encoding="utf-8")
    assert said(rust) == [("more/Cargo.toml", 2, "png")]


@pytest.mark.parametrize("text, name", [
    (LOCKED.format("enigo"), "enigo"),  # what another package brings stands in Cargo.lock alone
    (LOCKED.format("png").replace("registry+https://github.com/rust-lang/crates.io-index", "git+https://example.test/png"), "png"),
    (LOCKED.format("png").replace('checksum = "00"\n', ""), "png"),
    (OWN.replace("mine", "stranger"), "stranger"),
])
def test_a_locked_package_that_is_not_approved_or_from_elsewhere_is_found(rust, text, name):
    add(rust / "Cargo.lock", text)
    assert [(where, found) for where, _, found in said(rust)] == [("Cargo.lock", name)]


def test_an_entry_needs_a_reason_and_a_file_that_cannot_be_read_is_told(rust):
    (rust / "approved.toml").write_text('[packages]\npng = " "\n[network]\n"mine/src/server.rs" = "Serves the page"\n', encoding="utf-8")
    assert said(rust) == [("approved.toml", 1, "png")]
    (rust / "approved.toml").write_text("[packages\n", encoding="utf-8")
    assert {where for where, _, _ in said(rust)} >= {"approved.toml", "Cargo.toml", "Cargo.lock"}


def test_without_a_list_no_package_is_approved(rust):
    (rust / "approved.toml").unlink()
    assert {name for _, _, name in said(rust)} == {"png", "std::net", "TcpListener"}


def test_only_what_cargo_built_is_left_out(rust):
    for folder in (rust / "target" / "debug", rust / "mine" / "target"):
        folder.mkdir(parents=True)
        (folder / "made.rs").write_text("OpenProcess();\n", encoding="utf-8")
    assert said(rust) == [("mine/target/made.rs", 1, "OpenProcess")]


@pytest.mark.parametrize("line", [
    'let path = "books/functions.jsonl";', 'println!("{path}", path = "a.txt");', 'const A: &str = include_str!("../../../../data.json");',
    'static B: &[u8] = include_bytes!("../../../../lv.png");', 'include!(concat!(env!("OUT_DIR"), "/letters.rs"));', '#[path = "server.rs"] mod other;',
])
def test_ordinary_lines_are_not_refused(rust, line):
    add(rust / "mine" / "src" / "lib.rs", line + "\n")
    assert said(rust) == []


@pytest.mark.parametrize("text, name", [
    ('[lib]\npath = "../../outside/lib.rs"\n', "../../outside/lib.rs"), ('[[bin]]\nname = "a"\npath = "src/a.txt"\n', "src/a.txt"),
    ('[package]\nname = "more"\nbuild = "../../outside/build.rs"\n', "../../outside/build.rs"), ('[workspace]\nmembers = ["../../outside"]\n', "../../outside"),
    ('[patch.crates-io]\npng = { git = "https://example.test/png" }\n', "png"), ('[replace]\n"enigo:1.0.0" = { version = "1" }\n', "enigo"),
])
def test_a_manifest_that_builds_what_is_not_read_is_found(rust, text, name):
    (rust / "more").mkdir()
    (rust / "more" / "Cargo.toml").write_text(text, encoding="utf-8")
    assert [(where, found) for where, _, found in said(rust)] == [("more/Cargo.toml", name)]


def test_a_folder_inside_that_is_locked_by_itself_has_the_same_list(rust):
    (rust / "fuzz").mkdir()
    (rust / "fuzz" / "Cargo.toml").write_text('[package]\nname = "fuzz"\n[workspace]\n[dependencies]\nmine = { path = "../mine" }\npng = { version = "1", registry = "crates-io" }\n', encoding="utf-8")
    (rust / "fuzz" / "Cargo.lock").write_text(OWN + OWN.replace("mine", "fuzz") + LOCKED.format("png"), encoding="utf-8")
    assert said(rust) == []
