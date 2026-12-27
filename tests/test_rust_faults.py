"""Finding places for faults in Rust's source and rewriting it (tools/rust_faults.py). Nothing here builds, since Rust need not be installed."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import rust_faults as faults  # noqa: E402

FILE = "reader/src/one.rs"


def plan(text: str, *asked: str, **others: str) -> faults.Plan:
    """The faults of a file `one.rs`, beside other files by their names."""
    return faults.Plan({FILE: text, **{f"reader/src/{name}.rs": other for name, other in others.items()}}, list(asked))


def planted(text: str, *kinds: str, **others: str) -> list[tuple[str, str]]:
    """What becomes what in `one.rs`, of these kinds or of all."""
    return [(one.shown, one.to) for one in plan(text, **others).faults.values() if one.file == FILE and (not kinds or one.kind in kinds)]


def rewritten(text: str, *dropped: int) -> str:
    return plan(text).rewritten(set(dropped))[FILE].text


def test_a_number_is_written_a_step_down_and_a_step_up():
    assert planted("fn f() -> i64 { 24 }") == [("24", "23"), ("24", "25")]
    assert planted("fn f() -> f64 { 0.5 + 0.97 }") == [("0.5", "0.48"), ("0.5", "0.52"), ("0.97", "0.955"), ("0.97", "0.985")]
    assert planted("fn f() -> f64 { 0.0 }") == [("0.0", "-0.04"), ("0.0", "0.04")]
    assert rewritten("fn f() -> f32 { 1.5_f32 }") == "fn f() -> f32 { crate::faults::either(2, crate::faults::either(1, 1.5_f32, 1.44_f32), 1.56_f32) }"
    assert rewritten("fn f() -> i64 { 24 }", 1) == "fn f() -> i64 { crate::faults::either(2, 24, 25) }"
    assert rewritten("fn f() -> i64 { 24 }", 1, 2) == "fn f() -> i64 { 24 }"


@pytest.mark.parametrize("number, value, suffix", [("1_000", 1000, ""), ("0xff_u8", 255, "_u8"), ("0x1f32", 0x1F32, ""), ("2f64", 2.0, "f64"), ("1e3", 1000.0, ""), ("7usize", 7, "usize")])
def test_a_number_s_value_is_told_from_its_suffix(number, value, suffix):
    found = faults.value_of(number)
    assert found == (value, suffix) and type(found[0]) is type(value)


@pytest.mark.parametrize("text", [
    "const A: [u8; 3] = [1, 2, 3];",
    "static A: Label = Label { x: 207 };",
    "struct A { a: [u8; 3] }",
    "fn f(a: [u8; 3]) {}",
    "#[cfg(test)]\nmod tests { fn f() -> i64 { 3 } }",
    "#[cfg(test)]\n#[allow(unused)]\nfn f() -> i64 { 3 }",
    "macro_rules! m { () => { fn f() -> i64 { 3 } } }",
    "constants! { \"a:B\" => 3, }",
    "fn f() -> &str { /* 3 */ \"3 \\\" 4\" } // 5",
    "fn f<'a>(a: &'a str) -> char { r#\"3 \" 4\"#; '5' }",
    "fn f(a: (i64, i64)) -> i64 { a.0 }",
])
def test_what_is_no_number_in_a_function_is_passed_over(text):
    assert planted(text) == [] and plan(text).left_out == {}


@pytest.mark.parametrize("text, why", [
    ("fn f() { let a = [b; 3]; }", "in an array's length"),
    ("const fn f() -> i64 { 3 }", "in a const fn"),
    ("fn f() { const A: i64 = 3; }", "in a value that the compiler works out"),
    ("fn f() { a.chunks::<3>() }", "in a generic argument"),
    ("fn f() { if let Some(3) = a { b } }", "in a pattern"),
    ("fn f() { match a { 3 => b, _ => c } }", "in a pattern"),
    ("fn f() { a.map(|[3, b]| b) }", "in a pattern"),
    ("fn f() { matches!(a, Some(3)) }", "in a pattern"),
    ("fn f() { format!(\"{}\", 3) }", "in a macro"),
])
def test_a_place_where_no_call_can_stand_is_left_out_and_named(text, why):
    found = plan(text)
    assert found.faults == {} and found.left_out == {why: [f"{FILE}:1"]}


def test_beside_those_places_faults_are_planted():
    assert planted("fn f() { match a { 3 if b == 4 => 5, 6 => { 7 } 8 => 9, _ => vec![10; 11] } }", "number")[::2] == [(str(n), str(n - 1)) for n in (4, 5, 7, 9, 10, 11)]
    assert planted("static A: LazyLock<i64> = LazyLock::new(|| g(3)); static B: i64 = 4;") == [("3", "2"), ("3", "4")]
    assert planted("fn f() { matches!(a, [b, c] if b <= 3) }", "comparison", "number") == [("<=", "<"), ("3", "2"), ("3", "4")]
    assert planted("fn f() { for a in 0..3 { a.1.max(4) } }")[2:] == [("3", "2"), ("3", "4"), ("4", "3"), ("4", "5")]


def test_a_use_of_a_named_number_is_changed_and_its_value_told():
    assert planted("const NEAR: i64 = 3;\nfn f() -> i64 { NEAR }") == [("NEAR (3)", "NEAR - 1"), ("NEAR (3)", "NEAR + 1"), ("NEAR (3)", "NEAR * 3 + 5")]
    assert planted("const LIGHT: f64 = 0.5;\nfn f() -> f64 { LIGHT }") == [("LIGHT (0.5)", "0.48"), ("LIGHT (0.5)", "0.52"), ("LIGHT (0.5)", "1.5")]
    assert planted("const A: f64 = B / 2.0;\nfn f() -> f64 { A }") == [("A", "A * 0.96"), ("A", "A * 1.04"), ("A", "A * 3.0")]
    assert "crate::faults::either(1, Self::SIZE, Self::SIZE - 1)" in rewritten("impl A { const SIZE: usize = 4; fn f() -> usize { Self::SIZE } }")
    assert planted("const PLACE: Area = Area { top: 3 };\nfn f() -> Area { PLACE }") == []


def test_a_name_means_the_number_of_its_own_file_or_of_the_module_before_it():
    text = "const NEAR: i64 = 3;\nfn f() { NEAR; two::NEAR }"
    assert planted(text, two="pub const NEAR: f64 = 0.5;")[::3] == [("NEAR (3)", "NEAR - 1"), ("two::NEAR (0.5)", "0.48")]
    unclear = plan("use crate::all::*;\nfn f() { NEAR }", two="const NEAR: f64 = 0.5;", three="const NEAR: i64 = 5;")
    assert unclear.faults == {} and unclear.left_out == {"a name with several meanings": [f"{FILE}:2"]}


def test_a_comparison_is_turned_with_all_that_stands_beside_its_sign():
    assert rewritten("fn f() -> bool { a.b(c, d) + e >= g[h] }") == "fn f() -> bool { (if crate::faults::on(1) { a.b(c, d) + e > g[h] } else { a.b(c, d) + e >= g[h] }) }"
    assert rewritten("fn f() { a.any(|b: &u8| *b < c) }") == "fn f() { a.any(|b: &u8| (if crate::faults::on(1) { *b <= c } else { *b < c })) }"
    assert rewritten("fn f() { if a > b { c } }") == "fn f() { if (if crate::faults::on(1) { a >= b } else { a > b }) { c } }"
    assert planted("fn f() -> Vec<Vec<u8>> { g::<Option<A>>(a) }") == []


def test_a_condition_is_left_out():
    assert planted("fn f() -> bool { a && !b.c() && d }") == [("a &&", "left out"), ("&& !b.c()", "left out"), ("&& d", "left out")]
    assert rewritten("fn f() -> bool { a || b }") == "fn f() -> bool { (!crate::faults::on(1) && (a)) || (!crate::faults::on(2) && (b)) }"
    assert rewritten("fn f() -> bool { a && b }", 2) == "fn f() -> bool { (crate::faults::on(1) || (a)) && b }"
    assert planted("fn f() -> bool { a && b || c }", "condition") == [("a && b ||", "left out"), ("a &&", "left out"), ("&& b", "left out"), ("|| c", "left out")]
    let = plan("fn f() { if a && let Some(b) = c && d { e } }")
    assert [one.shown for one in let.faults.values()] == ["a &&", "&& d"] and let.left_out == {"a side with `let`": [f"{FILE}:1"] * 2}
    assert planted("fn f() { a.map(|| b); g(&&c) }") == []


def test_some_number_that_a_function_is_given_becomes_none():
    text = "const A: i64 = 3;\nfn f() { g(Some(-1), Some(A)); (Some(2), b); let c = Some(4); g(Some(d)) }"
    assert planted(text, "None") == [("Some(-1)", "None"), ("Some(A)", "None")]


def test_places_are_chosen_by_file_and_line():
    text = "fn f() {\n    3;\n    4 }"
    assert len(plan(text).faults) == 4
    assert [one.shown for one in plan(text, "one:3").faults.values()] == ["4", "4"]
    assert len(plan(text, "reader/one").faults) == 4 and not plan(text, "ne").faults


def test_a_place_is_told_by_line_and_column_whatever_letters_stand_before_it():
    source = "// …\nfn f() { \"é\"; 3 }".encode().decode("latin-1")
    found = plan(source).faults[1]
    assert (found.line, found.text) == (2, "fn f() { \"é\"; 3 }")


def refused(text: faults.Rewritten, piece: str) -> dict:
    start = text.text.index(piece)
    return {"spans": [{"file_name": FILE.replace("/", "\\"), "byte_start": start, "byte_end": start + len(piece), "is_primary": True}]}


def test_an_error_of_the_compiler_is_put_down_to_the_smallest_place_around_it():
    text = plan("fn f() { if a < 0 { b } }").rewritten(set())[FILE]
    assert faults.blamed(refused(text, "-1"), {FILE: text}) == {2}
    assert faults.blamed(refused(text, "a <= "), {FILE: text}) == {1}
    assert faults.blamed(refused(text, "crate::faults::either(3, crate::faults::either(2, 0, -1), 1)"), {FILE: text}) == {2, 3}
    assert faults.blamed(refused(text, "fn f"), {FILE: text}) == {1, 2, 3}  # on its line, for want of better


def test_every_file_of_the_reader_is_taken_apart_and_stays_as_it_is_without_faults():
    texts = {path.relative_to(ROOT / "rust").as_posix(): path.read_bytes().decode("latin-1") for package in faults.PACKAGES for path in (ROOT / "rust" / package / "src").rglob("*.rs")}
    found = faults.Plan(texts)
    assert {one.kind for one in found.faults.values()} == set(faults.KINDS)
    assert {name: one.text for name, one in found.rewritten(set(found.faults)).items()} == texts


def test_the_program_still_begins_as_the_tool_expects():
    """The tool puts a line at the beginning of `main` that switches the fault on."""
    assert (ROOT / "rust" / "dev" / "src" / "main.rs").read_text(encoding="utf-8").count(faults.MAIN) == 1
