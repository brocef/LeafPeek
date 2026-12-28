//! The list of what is forbidden, from `rules.txt`, and the names of it that a line holds.

use super::pattern::Pattern;

const LIST: &str = include_str!("rules.txt");

pub struct Rules {
    names: Pattern,
    commands: Pattern,
    imported: Vec<&'static str>,
    import: Pattern,
    importer: Pattern,
    command_only: Pattern,
    pub(super) rust_names: Pattern,
    pub(super) network: Pattern,
    pub(super) used_together: Pattern,
    pub(super) started: Pattern,
    pub(super) taken: Pattern,
    pub(super) comment: Pattern,
    pub(super) out_dir: Pattern,
    pub(super) listing_programs: Vec<&'static str>,
    pub(super) network_programs: Vec<&'static str>,
}

/// The lines of one part of the list.
fn part(name: &str) -> Vec<&'static str> {
    let lines = LIST.lines().filter(|line| !line.is_empty() && !line.starts_with('#'));
    lines.skip_while(|line| line.strip_prefix('[').and_then(|line| line.strip_suffix(']')) != Some(name)).skip(1).take_while(|line| !line.starts_with('[')).collect()
}

/// The expression for one of the names as a whole word, with one `A` or `W` allowed behind it. The longest is tried first, so that of two names where one
/// begins the other the longer is found.
fn words(mut names: Vec<&str>) -> String {
    names.sort_by_key(|name| std::cmp::Reverse(name.len()));
    format!("(?<![A-Za-z0-9_])((?:{})[AW]?)(?![A-Za-z0-9_])", names.join("|"))
}

/// The letters between two places.
pub(super) fn cut(text: &[char], (first, last): (usize, usize)) -> String {
    text.get(first..last).unwrap_or_default().iter().collect()
}

impl Rules {
    pub fn new() -> Result<Self, String> {
        let (commands, all) = (part("commands"), part("names"));
        let names = all.into_iter().filter(|name| !commands.contains(name)).collect();
        let pattern = |name: &str| {
            let found = part("patterns").into_iter().find_map(|line| line.strip_prefix(name)?.strip_prefix(' '));
            let (kind, text) = found.and_then(|line| line.split_once(' ')).ok_or(format!("the rules have no expression {name}"))?;
            Pattern::new(&text.replace("{rust}", &part("rust").join("|")), false, kind == "s")
        };
        Ok(Self {
            names: Pattern::new(&words(names), false, false)?,
            commands: Pattern::new(&words(commands), true, false)?,
            imported: part("imported"),
            import: pattern("import")?,
            importer: pattern("importer")?,
            command_only: pattern("command_only")?,
            rust_names: pattern("rust_names")?,
            network: pattern("network")?,
            used_together: pattern("used_together")?,
            started: pattern("started")?,
            taken: pattern("taken")?,
            comment: pattern("comment")?,
            out_dir: pattern("out_dir")?,
            listing_programs: part("listing programs"),
            network_programs: part("network programs"),
        })
    }

    /// The forbidden names in a line, in the order in which they stand there, each in the form found. In Rust (`python` false) without the packages with
    /// ordinary names, which are Python's.
    pub fn names(&self, line: &str, python: bool) -> Vec<String> {
        let text: Vec<char> = line.chars().collect();
        let mut found = Vec::new();
        for pattern in [&self.names, &self.commands] {
            found.extend(pattern.all(&text).iter().filter_map(|fit| fit.group(1)).map(|at| (at.0, cut(&text, at))));
        }
        let package = |module: &str| module.split('.').next().filter(|top| self.imported.contains(top)).map(str::to_owned);
        if python {
            for fit in self.import.all(&text) {
                let Some(at) = self.import.named(&fit, "modules").or_else(|| self.import.named(&fit, "module")) else { continue };
                let modules = cut(&text, at);
                found.extend(modules.split(',').filter_map(|module| package(python::words(module).next()?)).map(|top| (at.0, top)));
            }
            let named = |fit| self.importer.named(&fit, "module");
            found.extend(self.importer.all(&text).into_iter().filter_map(named).filter_map(|at| Some((at.0, package(&cut(&text, at))?))));
        }
        for fit in self.command_only.all(&text) {
            let word = ["w1", "w2", "w3"].into_iter().find_map(|name| self.command_only.named(&fit, name));
            found.extend(word.map(|at| (at.0, cut(&text, at))));
        }
        found.sort_by_key(|(at, _)| *at);
        found.into_iter().map(|(_, name)| name).collect()
    }
}
