"""tools/rust_reader.py: the files of the reader in Rust, without building them. That the real ones are whole is seen in tests/test_rust_reader_in_browser.py, which builds them."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "tools"))

import build_reader  # noqa: E402
import rust_reader  # noqa: E402

HEAD = b"\0asm\1\0\0\0"


def section(kind, content):
    size, written = len(content), b""
    while size > 127:
        written, size = written + bytes([size & 127 | 128]), size >> 7
    return bytes([kind]) + written + bytes([size]) + content


def test_only_what_tells_developers_of_the_program_is_left_out():
    kept = section(1, b"types") + section(10, b"x" * 300)
    assert rust_reader.bare(HEAD + section(0, b"\4name" + b"y" * 200) + kept + section(0, b"end")) == HEAD + kept
    with pytest.raises(build_reader.Stop, match="no WebAssembly"):
        rust_reader.bare(b"something else")


def a_package(folder, name, text=None, licence="MIT", source="https://example.invalid/one"):
    (folder / name).mkdir()
    if text is not None:
        (folder / name / "LICENSE-MIT").write_text(text, encoding="utf-8")
    return {"name": name, "version": "1.2.3", "license": licence, "repository": source, "source": "registry", "manifest_path": str(folder / name / "Cargo.toml")}


def test_a_package_without_a_text_takes_that_of_one_from_the_same_source_and_licence_alone(tmp_path):
    whole, bare = a_package(tmp_path, "whole", "the text"), a_package(tmp_path, "bare")
    texts = rust_reader.texts_of([whole, bare])
    assert "the text" in texts["whole", "1.2.3"] and "holds no text" in texts["bare", "1.2.3"] and "the text" in texts["bare", "1.2.3"]
    for other in (a_package(tmp_path, "of-another-licence", licence="Zlib"), a_package(tmp_path, "from-elsewhere", source="https://example.invalid/two"), a_package(tmp_path, "from-nowhere", source=None)):
        with pytest.raises(build_reader.Stop, match=f"no licence text in {other['name']} 1.2.3"):
            rust_reader.texts_of([whole, other])


@pytest.mark.parametrize("approved", [True, False])
def test_a_package_that_nobody_approved_stops_the_build(tmp_path, monkeypatch, approved):
    (tmp_path / "rust").mkdir()
    (tmp_path / "rust" / "approved.toml").write_text('[packages]\nknown = "why"\n' + ('new = "why"\n' if approved else ""), encoding="utf-8")
    packages = [{"name": name, "version": "1.0.0", "source": source} for name, source in (("known", "registry"), ("new", "registry"), ("only-for-building", "registry"), ("leafpeek-web", None))]
    monkeypatch.setattr(rust_reader, "_asked", lambda tree, program, *words: json.dumps({"packages": packages}) if words[0] == "metadata" else "leafpeek-web v1.0.0 (/a/folder)\nknown v1.0.0\nnew v1.0.0 (*)\n")
    if approved:
        assert [crate["name"] for crate in rust_reader.crates(tmp_path)] == ["known", "new"]
    else:
        with pytest.raises(build_reader.Stop, match="does not name new"):
            rust_reader.crates(tmp_path)


def test_what_sqlite_brings_with_it_has_its_licence(tmp_path):
    crate = next(iter(Path.home().glob(".cargo/registry/src/*/sqlite-wasm-rs-*/Cargo.toml")), None)
    text = rust_reader.musl_s(TREE)
    assert text.startswith("musl as a whole is licensed under the following standard MIT license") and "Rich Felker" in text and "Valentin Ochs" in text and "-----  " not in text
    if crate is None:
        pytest.skip("cargo has not fetched sqlite-wasm-rs on this computer")
    text = rust_reader.printf_s({"manifest_path": str(crate)})
    assert "Marco Paland" in text and text.splitlines()[0].strip() and "THE SOFTWARE IS PROVIDED" in text and "//" not in text
    with pytest.raises(build_reader.Stop, match="printf"):
        rust_reader.printf_s({"manifest_path": str(tmp_path / "Cargo.toml")})


def test_the_option_takes_no_other_but_the_folder(capsys):
    with pytest.raises(SystemExit):
        build_reader.main(["--rust", "--development"])
    assert "--rust knows none of the other options but --to" in capsys.readouterr().err
