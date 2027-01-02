//! For developers: compares the answers of the Rust reader with the books that Python wrote, and times it.

mod answers;
mod book;
#[cfg(target_os = "macos")]
mod capture_times;
mod cases;
mod changes;
mod commands_book;
mod development;
mod elements;
mod engine;
mod evenings;
mod faults;
mod functions;
mod guides;
mod gzip;
mod hidden;
mod host;
mod json_book;
mod keeping_out;
mod kit_answers;
mod kit_helpers;
mod kit_reader;
mod kit_states;
mod look_files;
mod mac;
mod making;
mod making_book;
mod market_now;
mod market_questions;
mod market_store;
mod market_year;
mod messages;
mod newer;
mod npc_prices;
#[cfg(test)]
mod on_and_off;
mod otherwise;
mod overlay;
mod own;
mod pictures;
mod played;
mod players_files;
mod plugin_program;
mod plugins;
mod process;
mod reading;
mod record_fast;
mod recorded;
mod replay_live;
mod rules;
mod screens;
mod server;
mod showable;
mod side_by_side;
#[cfg(test)]
mod strips;
mod testing;
mod through_overlay;
mod time;
mod together;
mod visits;
mod windows_book;
mod words;

use std::path::PathBuf;
use std::process::ExitCode;

const HELP: &str =
    "The answer books are in rust/books. Python wrote them, with scripts that are at the tag last-python (tools/answers*.py), but for those that `write-played` and `write-market` write, and two of plugins that
    are in TypeScript now.

leafpeek-dev books <book.jsonl> --pictures <folder> [--show] [--first]
    Reads every picture of an answer book and compares with what Python read. It prints how many differ and the pictures' numbers (their place in
    the book, from 1). The values themselves are printed with --show only: a book of recorded pictures holds the names of players.
    With --first it stops at the first picture that differs: for `leafpeek-dev faults`, which only asks whether any does.
leafpeek-dev functions <book.jsonl> [--show] [--first]
    The same for a book of single functions.
leafpeek-dev together <book.jsonl.gz> [--show] [--first]
    The same for several LeafPeeks on one database.
leafpeek-dev market-store <book.jsonl.gz> [--show] [--first]
    The same for what is asked of the Market Analyzer's store, prices and page.
leafpeek-dev engine <book.jsonl> --pictures <folder> [--show] [--first]
    The same for runs of the whole engine: after each observation its events, values and all else that it says.
leafpeek-dev visits <book.jsonl.gz> [--show] [--first]
    The same for the runs of the Market Analyzer's visits. It tells of a run that differs the first step that does.
leafpeek-dev evenings <market.jsonl.gz> [--show] [--first]
    The same for whole evenings of the Market Analyzer: what it draws, and what its database then holds. It tells of an evening that
    differs the first step that does.
leafpeek-dev host <book.jsonl> [--show] [--first]
    The same for the book of the host.
leafpeek-dev hidden <book.jsonl.gz> [--show] [--first]
    The same for what stays on the game while groups of drawings are hidden.
leafpeek-dev guides <book.jsonl> [--show] [--first]
    The same for how collection guides are read.
leafpeek-dev through-overlay <tracker.jsonl>
    Whether the overlay's own check takes all that the Progression Tracker draws in its book. The other plugins' books ask it while they are compared.
leafpeek-dev recordings <book.jsonl.gz> [--show] [--first]
    The same for the book of recordings, clips, labels and pictures sent as differences.
leafpeek-dev making <book.jsonl.gz> [--show] [--first]
    The same for the book of the commands that make tables and letters.
leafpeek-dev cutting <book.jsonl.gz> [--show] [--first]
    The same for the book of the commands that cut the items' pictures and the pointer's hand from recordings.
leafpeek-dev development <book.jsonl.gz> [--show] [--first]
    The same for the book of the Development plugin.
leafpeek-dev played <book.jsonl.gz> [--show] [--first]
    Plays the evenings of a book again that the Market Analyzer played (`write-played`), and compares every answer.
leafpeek-dev ground <book.jsonl> [--show] [--first]
    The same for the book of what a plugin draws.
leafpeek-dev server <book.jsonl> [--show] [--first]
    The same for the book of the page's server, the overlay's connection with a page, the icons, the logs and what LeafPeek tells of its reading.
leafpeek-dev overlay <book.jsonl.gz> [--show] [--first]
    The same for the book of the overlay.
leafpeek-dev screens <book.jsonl> --pictures <folder>
    The same for the book of recorded pictures of the screens before play, the Cash Shop and the window for changing the channel.
leafpeek-dev plugins <book.jsonl> [--show] [--first]
    The same for the book of the settings and the plugins.
leafpeek-dev commands <book.jsonl.gz> --pictures <repository> [--show] [--first]
    The same for the book of what the commands print and write.
leafpeek-dev rules <book.jsonl> [--show] [--first]
    The same for the book of what check-rules finds.
leafpeek-dev words <book.jsonl> [--show] [--first]
    The same for the book of the words behind `leafpeek`.
leafpeek-dev host-books <book.jsonl.gz> [--show] [--first]
    The same for the books settings, plugin-protocol and host-process.
leafpeek-dev mac <book.jsonl> [--show]
    The same for the book of the Mac's part. Drawings and widths of texts are compared on a Mac alone.
leafpeek-dev windows <book.jsonl.gz> [--show]
    The same for the book of the overlay on Windows. What GDI measures and draws is compared under the same Windows alone.
leafpeek-dev capture-times
    On a Mac, for the owner alone, with the game open: how many pictures a second macOS gives, one at a time and by one lasting capture. It keeps no picture.
leafpeek-dev showable <book.jsonl> --pictures <folder> [--show] [--first]
    The same for what of a picture may be shown to somebody else. With --show it prints the pictures' names and places in them, nothing that is read.
leafpeek-dev check-drawing [--drawn] [group]...
    Checks each line of the input as LeafPeek checks what a plugin draws, for a plugin with these groups. It writes a line for each: how much of the limits it takes, or
    why it is refused. With --drawn also the drawing as LeafPeek makes it.
leafpeek-dev check-view
    Checks each line of the input as the overlay checks a view. It writes a line for each: {}, or why the view or a drawing in it is refused.
leafpeek-dev plugin <name>
    A plugin as a program of its own, as any host starts it: market_analyzer.
leafpeek-dev host-process <folder> [the words of `leafpeek host-process`]
    One player's host with those plugins, which the book host-process starts.
leafpeek-dev time <list.jsonl> --pictures <folder> [--rounds 5]
    How long the pictures of a list, or of an answer book, take, as JSON: on one thread, with and without remembered answers.
leafpeek-dev unpack <book.jsonl> --pictures <folder> --to <folder>
    Writes the pictures of an answer book again, below another folder, as PNG files that are not packed: for who reads the book very often.
leafpeek-dev pixels <picture.png>...
    A checksum of each picture's pixels, to see that they are those that OpenCV gives.";

/// What stands after the command: files, and the options with their values.
#[derive(Default)]
struct Given {
    files: Vec<PathBuf>,
    pictures: Option<PathBuf>,
    to: Option<PathBuf>,
    rounds: Option<usize>,
    show: bool,
    first: bool,
}

fn given(words: impl Iterator<Item = String>) -> Result<Given, String> {
    let (mut found, mut words) = (Given::default(), words);
    while let Some(word) = words.next() {
        match word.as_str() {
            "--show" => found.show = true,
            "--first" => found.first = true,
            "--pictures" => found.pictures = Some(words.next().ok_or("--pictures needs a folder")?.into()),
            "--to" => found.to = Some(words.next().ok_or("--to needs a folder")?.into()),
            "--rounds" => {
                let rounds = words.next().and_then(|number| number.parse().ok()).filter(|&number| number > 0);
                found.rounds = Some(rounds.ok_or("--rounds needs a whole number above 0")?);
            }
            option if option.starts_with("--") => return Err(format!("unknown option {option}\n\n{HELP}")),
            _ => found.files.push(word.into()),
        }
    }
    Ok(found)
}

/// True when everything was equal, or done.
fn run(all: Vec<String>) -> Result<bool, String> {
    if let Some(code) = making::main(&all) {
        std::process::exit(code);
    }
    let mut words = all.into_iter();
    let command = words.next().unwrap_or_default();
    if command == "look" {
        return look_files::run(&words.collect::<Vec<_>>());
    }
    if command == "elements" {
        return elements::run(&words.collect::<Vec<_>>());
    }
    if command == "kit-answers" {
        return kit_answers::run(&words.collect::<Vec<_>>());
    }
    if command == "kit-states" {
        return kit_states::run(&words.collect::<Vec<_>>());
    }
    if command == "test" {
        return testing::run(&words.collect::<Vec<_>>());
    }
    if command == "faults" {
        return faults::run(&words.collect::<Vec<_>>());
    }
    if command == "market-questions" {
        return market_questions::run(&words.collect::<Vec<_>>(), std::io::stdin().lock());
    }
    if command == "market-year" {
        return market_year::year(&words.collect::<Vec<_>>());
    }
    if command == "market-same" {
        return market_year::compare(&words.collect::<Vec<_>>());
    }
    if command == "write-played" {
        return played::write(&words.collect::<Vec<_>>());
    }
    if command == "write-market" {
        return market_now::write(&words.collect::<Vec<_>>());
    }
    if command == "plugin" {
        return plugin_program::run(&words.next().unwrap_or_default()).map(|()| true);
    }
    if command == "kit-helpers" {
        return kit_helpers::run(&words.collect::<Vec<_>>(), std::io::stdin().lock(), std::io::stdout().lock());
    }
    if command == "kit-reader" {
        return kit_reader::run(std::io::stdin().lock(), std::io::stdout().lock());
    }
    if command == "check-drawing" {
        return plugins::check_drawings(&words.collect::<Vec<_>>(), std::io::stdin().lock(), std::io::stdout().lock());
    }
    if command == "check-view" {
        return plugins::check_views(std::io::stdin().lock(), std::io::stdout().lock());
    }
    if command == "host-process" {
        return process::run(&words.collect::<Vec<_>>()).map_err(|why| {
            eprintln!("{why}");
            std::process::exit(2); // Python's exit code for wrong words
        });
    }
    let given = given(words)?;
    let one_file = || match given.files.as_slice() {
        [file] => Ok(file.as_path()),
        files => Err(format!("{command} needs one file, not {}\n\n{HELP}", files.len())),
    };
    let pictures = || given.pictures.as_deref().ok_or(format!("{command} needs --pictures, the folder below which the pictures lie"));
    match command.as_str() {
        "books" => book::compare(one_file()?, pictures()?, given.show, given.first),
        "screens" => screens::compare(one_file()?, pictures()?),
        "functions" => functions::compare(one_file()?, given.show, given.first),
        "making" | "cutting" => making_book::compare(one_file()?, &command, given.show, given.first),
        "development" => development::compare(one_file()?, given.show, given.first),
        "played" => played::compare(one_file()?, given.show, given.first),
        "engine" => engine::compare(one_file()?, pictures()?, given.show, given.first),
        "visits" => visits::compare(one_file()?, given.show, given.first),
        "commands" => commands_book::compare(one_file()?, pictures()?, given.show, given.first),
        "rules" => rules::compare(one_file()?, given.show, given.first),
        "words" => words::compare(one_file()?, given.show, given.first),
        "through-overlay" => through_overlay::tracker(one_file()?),
        "evenings" => evenings::compare(one_file()?, given.show, given.first),
        "together" => together::compare(one_file()?, given.show, given.first),
        "market-store" => market_store::compare(one_file()?, given.show, given.first),
        "market-now" => market_now::compare(one_file()?, given.show),
        "server" => cases::compare(one_file()?, "server", server::answer, server::OTHERWISE, given.show, given.first),
        "host" => json_book::compare_but(one_file()?, "host-loop", host::WANTED, host::answer, given.show, given.first).map(|equal| through_overlay::some_views_went() && equal),
        "hidden" => hidden::compare(one_file()?, given.show, given.first),
        "guides" => json_book::compare(one_file()?, "guides", guides::answer, given.show, given.first),
        "recordings" => recorded::compare(one_file()?, given.show, given.first),
        "ground" => json_book::compare_but(one_file()?, "ground", &newer::in_ground(), web::proof::ground::answer, given.show, given.first),
        "plugins" => json_book::compare(one_file()?, "host-plugins", plugins::answer, given.show, given.first),
        "mac" => mac::compare(one_file()?, given.show),
        #[cfg(target_os = "macos")]
        "capture-times" => capture_times::run(),
        "windows" => windows_book::compare(one_file()?, given.show),
        "showable" => showable::compare(one_file()?, pictures()?, given.show, given.first),
        "overlay" => overlay::compare(one_file()?, given.show, given.first),
        "host-books" => plugins::books::compare(one_file()?, given.show, given.first),
        "time" => time::list(one_file()?, pictures()?, given.rounds.unwrap_or(5)).map(|()| true),
        "unpack" => pictures::unpack(&book::names(one_file()?)?, pictures()?, given.to.as_deref().ok_or("unpack needs --to, the folder to write to")?).map(|()| true),
        "pixels" => pictures::tell(&given.files).map(|()| true),
        _ => Err(format!(
            "{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{}\n{HELP}",
            testing::HELP,
            look_files::HELP,
            elements::HELP,
            kit_answers::HELP,
            kit_helpers::HELP,
            kit_reader::HELP,
            kit_states::HELP,
            faults::HELP,
            played::HELP,
            market_now::HELP,
            market_questions::HELP,
            market_year::HELP
        )),
    }
}

fn main() -> ExitCode {
    match run(std::env::args().skip(1).collect()) {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::FAILURE,
        Err(why) => {
            eprintln!("{why}");
            ExitCode::FAILURE
        }
    }
}
