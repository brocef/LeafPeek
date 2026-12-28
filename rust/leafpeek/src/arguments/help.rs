//! The help that a command prints, laid out as Python's argparse does it (`HelpFormatter`). Python colours it in a terminal; here it has no colours.

use python::count;

use super::wrap::wrap;
use super::{Argument, Count, Parser};

/// The farthest place at which the explanations begin.
const FARTHEST: usize = 24;
const SMALLEST: usize = 11;

/// What stands for an argument's value.
fn stand_in(argument: &Argument) -> String {
    match (argument.metavar, argument.choices.is_empty()) {
        (Some(metavar), _) => metavar.to_owned(),
        (None, false) => format!("{{{}}}", argument.choices.join(",")),
        (None, true) if argument.names.is_empty() => argument.dest.to_owned(),
        (None, true) => argument.dest.to_uppercase(),
    }
}

fn values(argument: &Argument) -> String {
    let one = stand_in(argument);
    match argument.count {
        Count::None => String::new(),
        Count::One | Count::Exactly(_) => one,
        Count::Optional => format!("[{one}]"),
        Count::Any => format!("[{one} ...]"),
        Count::Some => format!("{one} [{one} ...]"),
        Count::Command => format!("{one} ..."),
    }
}

/// How the argument stands in the list below the usage.
fn invocation(argument: &Argument) -> String {
    let names = argument.names.join(", ");
    match argument.count {
        _ if argument.names.is_empty() => stand_in(argument),
        Count::None => names,
        _ => format!("{names} {}", values(argument)),
    }
}

/// The argument in the usage.
fn in_usage(argument: &Argument) -> String {
    let Some(name) = argument.names.first() else { return values(argument) };
    let whole = if argument.count == Count::None { (*name).to_owned() } else { format!("{name} {}", values(argument)) };
    if argument.required { whole } else { format!("[{whole}]") }
}

/// Joins the parts into lines, each behind `indent` spaces; the first line has less room by `before`.
fn lines_of(parts: &[String], indent: usize, before: usize, width: usize) -> Vec<String> {
    let mut lines: Vec<String> = Vec::new();
    let (mut line, mut length) = (Vec::new(), before);
    for part in parts {
        if length + count(part) > width && !line.is_empty() {
            lines.push(" ".repeat(indent) + &line.join(" "));
            line.clear();
            length = indent;
        }
        line.push(part.as_str());
        length += count(part) + 1;
    }
    if !line.is_empty() {
        lines.push(" ".repeat(indent) + &line.join(" "));
    }
    lines
}

/// "usage: ..." with its end of line. `width` is the terminal's.
pub fn usage(parser: &Parser, width: usize) -> String {
    let width = width.saturating_sub(2);
    let shown = |options: bool| parser.arguments.iter().filter(move |one| !one.hidden && one.names.is_empty() != options).map(in_usage).collect::<Vec<_>>();
    let (options, places) = (shown(true), shown(false));
    let (prefix, program) = ("usage: ", parser.program.as_str());
    let all: Vec<String> = std::iter::once(program.to_owned()).chain(options.iter().cloned()).chain(places.iter().cloned()).collect();
    let line = all.join(" ");
    if prefix.len() + count(&line) <= width {
        return format!("{prefix}{line}\n");
    }
    let lines = if (prefix.len() + count(program)) * 4 <= width * 3 {
        let indent = prefix.len() + count(program) + 1;
        // Each parser has the option --help, so the first lines always hold options
        let first: Vec<String> = std::iter::once(program.to_owned()).chain(options).collect();
        let mut lines = lines_of(&first, indent, prefix.len(), width);
        if let Some(first) = lines.first_mut() {
            *first = first.trim_start().to_owned();
        }
        lines.extend(lines_of(&places, indent, indent, width));
        lines
    } else {
        let both: Vec<String> = options.iter().chain(&places).cloned().collect();
        let mut lines = lines_of(&both, prefix.len(), prefix.len(), width);
        if lines.len() > 1 {
            lines = lines_of(&options, prefix.len(), prefix.len(), width);
            lines.extend(lines_of(&places, prefix.len(), prefix.len(), width));
        }
        lines.insert(0, program.to_owned());
        lines
    };
    format!("{prefix}{}\n", lines.join("\n"))
}

/// One line of a list: how far it stands in, what it is, and its explanation.
type Entry = (usize, String, String);

fn entries(argument: &Argument) -> Vec<Entry> {
    let own = (2, invocation(argument), argument.help.clone());
    std::iter::once(own).chain(argument.commands.iter().map(|command| (4, command.name.to_owned(), command.listed.clone()))).collect()
}

fn listed((indent, what, help): &Entry, longest: usize, width: usize) -> String {
    let farthest = FARTHEST.min(width.saturating_sub(20).max(4));
    let place = (longest + 2).min(farthest);
    let room = place.saturating_sub(indent + 2);
    let start = format!("{}{what}", " ".repeat(*indent));
    let mut lines = wrap(help, width.saturating_sub(place).max(SMALLEST)).into_iter();
    let Some(first) = lines.next() else { return start + "\n" };
    let mut found = if count(what) <= room { format!("{start}{}  {first}\n", " ".repeat(room - count(what))) } else { format!("{start}\n{}{first}\n", " ".repeat(place)) };
    for line in lines {
        found += &format!("{}{line}\n", " ".repeat(place));
    }
    found
}

/// What `--help` prints. `width` is the terminal's.
pub fn help(parser: &Parser, width: usize) -> String {
    let narrower = width.saturating_sub(2);
    let text = |text: &str| wrap(text, narrower.max(SMALLEST)).join("\n") + "\n";
    let of = |options: bool| parser.arguments.iter().filter(move |one| !one.hidden && one.names.is_empty() != options).flat_map(entries).collect::<Vec<_>>();
    let groups = [("positional arguments", of(false)), ("options", of(true))];
    let longest = groups.iter().flat_map(|(_, entries)| entries).map(|(indent, what, _)| indent + count(what)).max().unwrap_or_default();
    let mut found = usage(parser, width);
    if !parser.description.is_empty() {
        found += &format!("\n{}", text(&parser.description));
    }
    for (title, entries) in groups.iter().filter(|(_, entries)| !entries.is_empty()) {
        found += &format!("\n{title}:\n");
        entries.iter().for_each(|entry| found += &listed(entry, longest, narrower));
    }
    found
}
