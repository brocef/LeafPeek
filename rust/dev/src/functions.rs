//! Compares single functions with what OpenCV, NumPy or LeafPeek's Python gave for the same input. How it is done, and how near an answer must
//! come, is in `web::proof`, so that a browser compares in the same way.

use std::collections::BTreeMap;
use std::path::Path;

use python::sha256;

use crate::book;

/// The cases of one function.
#[derive(Default)]
struct Cases {
    equal: usize,
    /// Not equal to the last bit, but as near as the spec asks.
    allowed: usize,
    /// The numbers of the lines after the first that differ.
    different: Vec<usize>,
    /// How many could not be asked, since Rust does not know the function or an argument.
    not_asked: usize,
    /// The largest difference of a number.
    furthest: f64,
}

/// Compares, prints for each function how many cases differ and by how much at most, and says whether nothing differs by more than is allowed. With
/// `first` it stops after the first case that differs or could not be asked. The checksum at the end is that of all answers of Rust: with the same
/// one elsewhere, Rust gave the same there to the last bit.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let mut functions: BTreeMap<String, Cases> = BTreeMap::new();
    let mut answers = String::new();
    for (line, text) in (1..).zip(&book::lines(file, "functions")?) {
        let found = web::proof::compare(text).map_err(|why| format!("case {line}: {why}"))?;
        let cases = functions.entry(found.function.clone()).or_default();
        match found.verdict {
            "equal" => cases.equal += 1,
            "allowed" => cases.allowed += 1,
            "not asked" => cases.not_asked += 1,
            _ => cases.different.push(line),
        }
        cases.furthest = cases.furthest.max(found.off);
        match &found.answer {
            Ok(answer) => {
                let answer = answer.to_string();
                if show && found.verdict != "equal" {
                    println!("case {line}, {}, {}: Rust {answer}", found.function, found.verdict);
                }
                answers += &answer;
            }
            Err(why) => println!("case {line}, {}: {why}", found.function),
        }
        answers.push('\n');
        if first && !matches!(found.verdict, "equal" | "allowed") {
            break;
        }
    }
    for (name, cases) in &functions {
        println!("{name}: {} equal, {} allowed; by {:.1e} at most", cases.equal, cases.allowed, cases.furthest);
        if !cases.different.is_empty() {
            println!("  DIFFERENT: {}", book::first_ten(cases.different.iter()));
        }
        if cases.not_asked > 0 {
            println!("  NOT ASKED: {}", cases.not_asked);
        }
    }
    println!("checksum of Rust's answers: {}", sha256::of(answers.as_bytes()));
    if functions.is_empty() {
        println!("The book has no case, so nothing was compared.");
    }
    Ok(!functions.is_empty() && functions.values().all(|cases| cases.different.is_empty() && cases.not_asked == 0))
}

#[cfg(test)]
mod tests {
    use super::compare;

    #[test]
    fn with_first_no_case_is_asked_after_one_that_could_not_be() -> Result<(), std::io::Error> {
        let book = std::env::temp_dir().join(format!("leafpeek-dev-functions-{}.jsonl", std::process::id()));
        // The second case is none, which only a program that goes on can find out.
        std::fs::write(&book, "{\"book\": \"functions\", \"format\": 1}\n{\"function\": \"no such\", \"case\": \"\", \"arguments\": {}, \"answer\": 1}\n[]\n")?;
        let (first, all) = (compare(&book, false, true), compare(&book, false, false));
        std::fs::remove_file(&book)?;
        assert_eq!(first, Ok(false));
        assert!(all.is_err());
        Ok(())
    }
}
