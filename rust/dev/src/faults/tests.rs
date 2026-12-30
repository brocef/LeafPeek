//! Finding places for faults and rewriting the source. The cases are those of `tests/test_rust_faults.py`.

use types::Json;

use super::rewritten::{Rewritten, blamed, rewritten};
use super::source::{Number, Plan, value_of};
use super::*;

const FILE: &str = "reader/src/one.rs";

/// The faults of a file `one.rs`, beside other files by their names.
fn plan(text: &str, asked: &[&str], others: &[(&str, &str)]) -> Plan {
    let others = others.iter().map(|(name, text)| (format!("reader/src/{name}.rs"), (*text).to_owned()));
    let asked: Vec<String> = asked.iter().map(|one| (*one).to_owned()).collect();
    Plan::new(std::iter::once((FILE.to_owned(), text.to_owned())).chain(others).collect(), &asked)
}

/// What becomes what in `one.rs`, of these kinds or of all.
fn planted_beside(text: &str, kinds: &[&str], others: &[(&str, &str)]) -> Vec<(String, String)> {
    let plan = plan(text, &[], others);
    plan.faults.into_iter().filter(|one| one.file == FILE && (kinds.is_empty() || kinds.contains(&one.kind))).map(|one| (one.shown, one.to)).collect()
}

fn planted(text: &str, kinds: &[&str]) -> Vec<(String, String)> {
    planted_beside(text, kinds, &[])
}

fn pairs(pairs: &[(&str, &str)]) -> Vec<(String, String)> {
    pairs.iter().map(|(shown, to)| ((*shown).to_owned(), (*to).to_owned())).collect()
}

/// The text with every fault but these.
fn written(text: &str, dropped: &[u32]) -> String {
    let dropped = dropped.iter().map(|number| (*number, String::new())).collect();
    rewritten(&plan(text, &[], &[]), &dropped).remove(FILE).map(|one| one.text).unwrap_or_default()
}

/// Why nothing can stand in the only place of the file.
fn left_out(text: &str) -> Vec<(&'static str, Vec<String>)> {
    let plan = plan(text, &[], &[]);
    assert_eq!(plan.faults, [], "{text}");
    plan.left_out
}

#[test]
fn a_number_is_written_a_step_down_and_a_step_up() {
    assert_eq!(planted("fn f() -> i64 { 24 }", &[]), pairs(&[("24", "23"), ("24", "25")]));
    assert_eq!(planted("fn f() -> f64 { 0.5 + 0.97 }", &[]), pairs(&[("0.5", "0.48"), ("0.5", "0.52"), ("0.97", "0.955"), ("0.97", "0.985")]));
    assert_eq!(planted("fn f() -> f64 { 0.0 }", &[]), pairs(&[("0.0", "-0.04"), ("0.0", "0.04")]));
    assert_eq!(written("fn f() -> f32 { 1.5_f32 }", &[]), "fn f() -> f32 { crate::faults::either(2, crate::faults::either(1, 1.5_f32, 1.44_f32), 1.56_f32) }");
    assert_eq!(written("fn f() -> i64 { 24 }", &[1]), "fn f() -> i64 { crate::faults::either(2, 24, 25) }");
    assert_eq!(written("fn f() -> i64 { 24 }", &[1, 2]), "fn f() -> i64 { 24 }");
}

#[test]
fn a_number_s_value_is_told_from_its_suffix() {
    let whole = [("1_000", 1000, ""), ("0xff_u8", 255, "_u8"), ("0x1f32", 0x1f32, ""), ("7usize", 7, "usize"), ("0b101", 5, "")];
    for (number, value, suffix) in whole {
        assert_eq!(value_of(number), (Number::Whole(value), suffix), "{number}");
    }
    for (number, value, suffix) in [("2f64", 2.0, "f64"), ("1e3", 1000.0, ""), ("2.", 2.0, "")] {
        assert_eq!(value_of(number), (Number::Float(value), suffix), "{number}");
    }
}

#[test]
fn what_is_no_number_in_a_function_is_passed_over() {
    let all = [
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
        "fn f() { 'é'; '\\u{3}'; b'\\x03'; '\\''; b\"3\" }",
        "fn f(a: (i64, i64)) -> i64 { a.0 }",
    ];
    for text in all {
        assert_eq!(left_out(text), [], "{text}");
    }
}

#[test]
fn a_place_where_no_call_can_stand_is_left_out_and_named() {
    let all = [
        ("fn f() { let a = [b; 3]; }", "in an array's length"),
        ("const fn f() -> i64 { 3 }", "in a const fn"),
        ("fn f() { const A: i64 = 3; }", "in a value that the compiler works out"),
        ("fn f() { a.chunks::<3>() }", "in a generic argument"),
        ("fn f() { if let Some(3) = a { b } }", "in a pattern"),
        ("fn f() { match a { 3 => b, _ => c } }", "in a pattern"),
        ("fn f() { a.map(|[3, b]| b) }", "in a pattern"),
        ("fn f() { matches!(a, Some(3)) }", "in a pattern"),
        ("fn f() { format!(\"{}\", 3) }", "in a macro"),
    ];
    for (text, why) in all {
        assert_eq!(left_out(text), [(why, vec![format!("{FILE}:1")])], "{text}");
    }
}

#[test]
fn beside_those_places_faults_are_planted() {
    let text = "fn f() { match a { 3 if b == 4 => 5, 6 => { 7 } 8 => 9, _ => vec![10; 11] } }";
    let found = planted(text, &["number"]);
    assert_eq!(found.into_iter().step_by(2).map(|(shown, _)| shown).collect::<Vec<_>>(), ["4", "5", "7", "9", "10", "11"]);
    let text = "static A: LazyLock<i64> = LazyLock::new(|| g(3)); static B: i64 = 4;";
    assert_eq!(planted(text, &[]), pairs(&[("3", "2"), ("3", "4")]));
    assert_eq!(planted("fn f() { matches!(a, [b, c] if b <= 3) }", &["comparison", "number"]), pairs(&[("<=", "<"), ("3", "2"), ("3", "4")]));
    let found = planted("fn f() { for a in 0..3 { a.1.max(4) } }", &[]);
    assert_eq!(found.get(2..), Some(&pairs(&[("3", "2"), ("3", "4"), ("4", "3"), ("4", "5")])[..]));
}

#[test]
fn what_is_matched_may_have_blocks_of_its_own() {
    for matched in ["if x { y } else { z }", "if x { y } else if y { z } else { x }", "if let Some(x) = y { x } else { z }", "match x { _ => y }", "unsafe { x }", "x"] {
        let text = format!("fn f() -> i64 {{ match {matched} {{ Some(7) if x => {{ 24 }} _ => z }} }}");
        assert_eq!(planted(&text, &["number"]), pairs(&[("24", "23"), ("24", "25")]), "{text}");
    }
}

#[test]
fn a_use_of_a_named_number_is_changed_and_its_value_told() {
    let near = [("NEAR (3)", "NEAR - 1"), ("NEAR (3)", "NEAR + 1"), ("NEAR (3)", "NEAR * 3 + 5")];
    assert_eq!(planted("const NEAR: i64 = 3;\nfn f() -> i64 { NEAR }", &[]), pairs(&near));
    let light = [("LIGHT (0.5)", "0.48"), ("LIGHT (0.5)", "0.52"), ("LIGHT (0.5)", "1.5")];
    assert_eq!(planted("const LIGHT: f64 = 0.5;\nfn f() -> f64 { LIGHT }", &[]), pairs(&light));
    assert_eq!(planted("const A: f64 = B / 2.0;\nfn f() -> f64 { A }", &[]), pairs(&[("A", "A * 0.96"), ("A", "A * 1.04"), ("A", "A * 3.0")]));
    assert_eq!(planted("const DOWN: i64 = -3;\nfn f() -> i64 { DOWN }", &[]).first(), Some(&("DOWN (-3)".to_owned(), "DOWN - 1".to_owned())));
    assert!(written("impl A { const SIZE: usize = 4; fn f() -> usize { Self::SIZE } }", &[]).contains("crate::faults::either(1, Self::SIZE, Self::SIZE - 1)"));
    assert_eq!(planted("const PLACE: Area = Area { top: 3 };\nfn f() -> Area { PLACE }", &[]), []);
}

#[test]
fn a_name_means_the_number_of_its_own_file_or_of_the_module_before_it() {
    let text = "const NEAR: i64 = 3;\nfn f() { NEAR; two::NEAR }";
    let found: Vec<_> = planted_beside(text, &[], &[("two", "pub const NEAR: f64 = 0.5;")]).into_iter().step_by(3).collect();
    assert_eq!(found, pairs(&[("NEAR (3)", "NEAR - 1"), ("two::NEAR (0.5)", "0.48")]));
    let used = planted_beside("use crate::two::{self, NEAR};\nfn f() { NEAR }", &[], &[("two", "pub const NEAR: i64 = 5;"), ("three", "const NEAR: f64 = 0.5;")]);
    assert_eq!(used.first(), Some(&("NEAR (5)".to_owned(), "NEAR - 1".to_owned())));
    let unclear = plan("use crate::all::*;\nfn f() { NEAR }", &[], &[("two", "const NEAR: f64 = 0.5;"), ("three", "const NEAR: i64 = 5;")]);
    assert_eq!((unclear.faults, unclear.left_out), (Vec::new(), vec![("a name with several meanings", vec![format!("{FILE}:2")])]));
}

#[test]
fn a_comparison_is_turned_with_all_that_stands_beside_its_sign() {
    let wanted = "fn f() -> bool { (if crate::faults::on(1) { a.b(c, d) + e > g[h] } else { a.b(c, d) + e >= g[h] }) }";
    assert_eq!(written("fn f() -> bool { a.b(c, d) + e >= g[h] }", &[]), wanted);
    let wanted = "fn f() { a.any(|b: &u8| (if crate::faults::on(1) { *b <= c } else { *b < c })) }";
    assert_eq!(written("fn f() { a.any(|b: &u8| *b < c) }", &[]), wanted);
    assert_eq!(written("fn f() { if a > b { c } }", &[]), "fn f() { if (if crate::faults::on(1) { a >= b } else { a > b }) { c } }");
    assert_eq!(planted("fn f() -> Vec<Vec<u8>> { g::<Option<A>>(a) }", &[]), []);
}

#[test]
fn a_condition_is_left_out() {
    let out = |shown: &[&str]| shown.iter().map(|one| ((*one).to_owned(), "left out".to_owned())).collect::<Vec<_>>();
    assert_eq!(planted("fn f() -> bool { a && !b.c() && d }", &[]), out(&["a &&", "&& !b.c()", "&& d"]));
    assert_eq!(written("fn f() -> bool { a || b }", &[]), "fn f() -> bool { (!crate::faults::on(1) && (a)) || (!crate::faults::on(2) && (b)) }");
    assert_eq!(written("fn f() -> bool { a && b }", &[2]), "fn f() -> bool { (crate::faults::on(1) || (a)) && b }");
    assert_eq!(planted("fn f() -> bool { a && b || c }", &["condition"]), out(&["a && b ||", "a &&", "&& b", "|| c"]));
    let with = plan("fn f() { if a && let Some(b) = c && d { e } }", &[], &[]);
    assert_eq!(with.faults.iter().map(|one| one.shown.as_str()).collect::<Vec<_>>(), ["a &&", "&& d"]);
    assert_eq!(with.left_out, [("a side with `let`", vec![format!("{FILE}:1"); 2])]);
    assert_eq!(planted("fn f() { a.map(|| b); g(&&c) }", &[]), []);
}

#[test]
fn some_number_that_a_function_is_given_becomes_none() {
    let text = "const A: i64 = 3;\nfn f() { g(Some(-1), Some(A)); (Some(2), b); let c = Some(4); g(Some(d)) }";
    assert_eq!(planted(text, &["None"]), pairs(&[("Some(-1)", "None"), ("Some(A)", "None")]));
}

#[test]
fn places_are_chosen_by_file_and_line() {
    let text = "fn f() {\n    3;\n    4 }";
    assert_eq!(plan(text, &[], &[]).faults.len(), 4);
    assert_eq!(plan(text, &["one:3"], &[]).faults.iter().map(|one| one.shown.as_str()).collect::<Vec<_>>(), ["4", "4"]);
    assert_eq!((plan(text, &["reader/one"], &[]).faults.len(), plan(text, &["ne"], &[]).faults.len()), (4, 0));
}

#[test]
fn a_place_is_told_by_line_and_column_whatever_letters_stand_before_it() {
    let plan = plan("// …\nfn f() { \"é\"; 3 }", &[], &[]);
    let fault = plan.fault(1).map(|one| (one.line, one.column, one.text.as_str()));
    assert_eq!(fault, Some((2, 16, "fn f() { \"é\"; 3 }"))); // in bytes, as the compiler counts
}

fn refused(text: &Rewritten, piece: &str) -> Result<Json, String> {
    let start = text.text.find(piece).ok_or("no such piece")?;
    let file = FILE.replace('/', "\\\\");
    Json::parse(&format!(r#"{{"spans": [{{"file_name": "{file}", "byte_start": {start}, "byte_end": {}, "is_primary": true}}]}}"#, start + piece.len()))
}

#[test]
fn an_error_of_the_compiler_is_put_down_to_the_smallest_place_around_it() -> Result<(), String> {
    let texts = rewritten(&plan("fn f() { if a < 0 { b } }", &[], &[]), &BTreeMap::new());
    let text = texts.get(FILE).ok_or("no text")?;
    let whole = "crate::faults::either(3, crate::faults::either(2, 0, -1), 1)";
    for (piece, faults) in [("-1", &[2][..]), ("a <= ", &[1]), (whole, &[2, 3]), ("fn f", &[1, 2, 3])] {
        assert_eq!(blamed(&refused(text, piece)?, &texts).into_iter().collect::<Vec<_>>(), faults, "{piece}"); // the last on its line, for want of better
    }
    Ok(())
}

/// Of every package, not only of those that are planted without being named.
#[test]
fn every_file_is_taken_apart_and_stays_as_it_is_without_faults() -> Result<(), String> {
    let rust = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let entries = std::fs::read_dir(&rust).map_err(|error| error.to_string())?;
    let packages: Vec<String> = entries.flatten().filter(|one| one.path().join("src").is_dir()).map(|one| one.file_name().to_string_lossy().into_owned()).collect();
    assert!(packages.len() > 20);
    let texts = sources(&rust, &packages)?;
    let plan = Plan::new(texts.clone(), &[]);
    assert_eq!(plan.counts().len(), KINDS.len());
    let all = plan.faults.iter().map(|one| (one.number, String::new())).collect();
    let without = rewritten(&plan, &all);
    for (name, text) in texts {
        assert!(without.get(&name).is_some_and(|one| one.text == text), "{name}");
    }
    Ok(())
}

/// The command puts a line at the beginning of `main` that switches the fault on.
#[test]
fn the_program_still_begins_as_the_command_expects() {
    assert_eq!(include_str!("../main.rs").replace("\r\n", "\n").matches(built::MAIN).count(), 1);
}

#[test]
fn the_words_are_places_and_options() -> Result<(), String> {
    let words = |words: &str| given(&words.split_whitespace().map(str::to_owned).collect::<Vec<_>>());
    let found = words("status_bar scale:95 --book helpers --jobs 3")?;
    assert_eq!((found.places.len(), found.books, found.jobs, found.only_list), (2, vec!["helpers".to_owned()], 3, false));
    assert!(words("--package a").is_err() && words("--package a --list").is_ok() && words("--package a --tests a").is_ok());
    assert!(words("--jobs 0").is_err() && words("--jobs").is_err() && words("--other").is_err() && words("--tests a --book b").is_err());
    Ok(())
}
