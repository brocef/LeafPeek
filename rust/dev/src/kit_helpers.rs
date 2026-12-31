//! `leafpeek-dev kit-helpers`: what the helpers of the plugin kit (`web/plugin-kit/src/helpers/`) need of Rust. It writes the measures of the names' letters for them, and answers
//! made-up questions, so that a test can compare the two.

use std::collections::BTreeMap;
use std::fmt::Write as _;
use std::io::{BufRead, Write};
use std::path::PathBuf;

use picture::LetterSet;
use reader::name_box::{Seen, said_of};
use reader::names::FONT;
use serde_json::{Value, json};

use crate::look_files::{words_of, write_or_check};

pub const HELP: &str = "leafpeek-dev kit-helpers [--copy <repository>] [--check]
    Writes web/plugin-kit/src/helpers/letters.ts, by which the plugin kit compares a seller's name, from the names' letters. With --check it writes nothing, and
    fails when the file is not what it would write.
leafpeek-dev kit-helpers --answer
    Answers questions of the form of rust/books/helpers.jsonl, one a line on the input, as the helpers in Rust do.";

const LETTERS: &str = "web/plugin-kit/src/helpers/letters.ts";

/// True when everything was written or answered, or with `--check` when nothing has to be written.
pub fn run(words: &[String], input: impl BufRead, output: impl Write) -> Result<bool, String> {
    if words == ["--answer"] {
        return answer_all(input, output).map(|()| true);
    }
    let (top, check) = words_of(words, "kit-helpers", HELP)?;
    write_or_check(&top, vec![(PathBuf::from(LETTERS), letters())], check, "the names' letters", "kit-helpers")
}

fn answer_all(input: impl BufRead, mut output: impl Write) -> Result<(), String> {
    for (number, line) in (1..).zip(input.lines()) {
        let line = line.map_err(|error| error.to_string())?;
        let answer = answer(&line).map_err(|why| format!("question {number}: {why}"))?;
        writeln!(output, "{answer}").map_err(|error| error.to_string())?;
    }
    Ok(())
}

fn answer(line: &str) -> Result<Value, String> {
    let mut question: Value = serde_json::from_str(line).map_err(|error| error.to_string())?;
    let given = |name: &str| question.get("arguments").and_then(|given| given.get(name));
    let text = |name: &str| given(name).and_then(Value::as_str);
    match question.get("function").and_then(Value::as_str) {
        Some("same_name") => Ok(json!(plugin::same_name(text("name"), text("folded")))),
        Some("compare_letters") => {
            let seen: Vec<Seen> = serde_json::from_value(given("seen").cloned().unwrap_or_default()).map_err(|error| error.to_string())?;
            let width = given("width").and_then(Value::as_u64).and_then(|width| usize::try_from(width).ok()).ok_or("no width")?;
            let said = said_of(text("name").ok_or("no name")?, &seen, width);
            Ok(json!({"agree": said.agree, "against": said.against}))
        }
        _ => {
            // The comparison asks for the answer of the book, and gives that of Rust whatever it is
            question.as_object_mut().ok_or("no question")?.insert("answer".to_owned(), Value::Null);
            web::proof::compare(&question.to_string())?.answer
        }
    }
}

/// How far each letter and digit moves the pen, where its ink begins from there, and how many columns the ink has. Without the capital I, as the font has none.
fn letters() -> String {
    let mut found = "// Written by `cargo dev kit-helpers` from the letters by which LeafPeek reads names. Never edit this by hand: run the command after a change of them.\n\n\
                     /** Of each letter: how far it moves the pen, where its ink begins from there, and how many columns the ink has. First those of a Mac, then those of Windows. */\n\
                     export const LETTERS: readonly Readonly<Record<string, readonly [advance: number, before: number, ink: number]>>[] = [\n"
        .to_owned();
    for set in [LetterSet::Crossover, LetterSet::Windows] {
        let font = FONT.of(set);
        let measured = font.letters().filter_map(|(name, glyph)| {
            let letter = name.chars().next().filter(|letter| name.len() == 1 && letter.is_ascii_alphanumeric())?;
            let runs = picture::columns(glyph.ink.view());
            let (first, end) = (runs.first()?.start, runs.last()?.end);
            Some((letter, (font.advance(name).ok()?, glyph.before + i32::try_from(first).ok()?, end - first)))
        });
        let measured: BTreeMap<char, (i32, i32, usize)> = measured.collect();
        found += "  {\n";
        for some in measured.iter().collect::<Vec<_>>().chunks(10) {
            let line: Vec<String> = some.iter().map(|(letter, (advance, before, ink))| format!("{letter}: [{advance}, {before}, {ink}]")).collect();
            let _ = writeln!(found, "    {},", line.join(", "));
        }
        found += "  },\n";
    }
    found + "];\n"
}
