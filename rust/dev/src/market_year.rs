//! `leafpeek-dev market-year` and `market-same`: the Rust side of the comparison that `tools/market-year.mjs` makes. Old shop visits are summed up by the Market Analyzer in TypeScript, and no price may change by that.

use std::fs;
use std::path::Path;

use market::proof::same::same;
use market::proof::year::{SMALL, YEAR, write};

pub const HELP: &str = "leafpeek-dev market-year <folder> [--small]
    Writes two made-up stores of shops into this folder, which has to be there: year.sqlite3, and second.sqlite3 with what the first one lacks. Beside them names.txt with all items, and it prints a checksum of each.
    They are the same each time and on every computer. --small: 90 days of 20 shops, and not 365 of 100.
leafpeek-dev market-same <old.sqlite3> <new.sqlite3> <names.txt> <now> <whole>
    Asks a store of today's form, and one that the plugin in TypeScript made of it, for everything that a player is told at this moment, and prints for each kind of question how many answers differ. Both moments are
    seconds since 1970. From the second one on, visits are not summed up.
    `node tools/market-year.mjs` does all of it (CONTRIBUTING.md).";

/// True when both stores are written.
pub fn year(words: &[String]) -> Result<bool, String> {
    let (folder, size) = match words {
        [folder] => (folder, YEAR),
        [folder, small] if small == "--small" => (folder, SMALL),
        _ => return Err(HELP.to_owned()),
    };
    let (year, second) = write(Path::new(folder), size)?;
    println!("year {year:016x}\nsecond {second:016x}");
    Ok(true)
}

/// True when it has printed how the two compare, whatever that is.
pub fn compare(words: &[String]) -> Result<bool, String> {
    let [old, new, names, now, whole] = words else { return Err(HELP.to_owned()) };
    let names: Vec<String> = fs::read_to_string(names).map_err(|error| format!("{names}: {error}"))?.lines().map(str::to_owned).collect();
    let seconds = |one: &String| one.parse::<f64>().map_err(|_| format!("{one} is no number of seconds"));
    println!("{}", same(Path::new(old), Path::new(new), seconds(now)?, seconds(whole)?, &names)?.written());
    Ok(true)
}
