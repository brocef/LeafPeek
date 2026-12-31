//! Nobody else's plugin gets a title by which it would pass for one of LeafPeek's. That the view says where each comes from is tested in `following.rs`, which has a
//! whole host.

use std::path::Path;
use std::sync::{Arc, Mutex, PoisonError};

use leafpeek_host::given::{CoreLog, Level, Line, Log};
use leafpeek_host::plugins::{Manifest, told_apart};

#[derive(Default)]
struct Told(Mutex<Vec<Line>>);

impl CoreLog for Told {
    fn take(&self, line: Line) {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).push(line);
    }
}

impl Told {
    fn all(&self) -> Vec<(Level, String)> {
        std::mem::take(&mut *self.0.lock().unwrap_or_else(PoisonError::into_inner)).into_iter().map(|line| (line.level, line.text)).collect()
    }
}

fn read(name: &str, yaml: &str, log: &Log) -> Result<Manifest, String> {
    Manifest::of(format!("command: [x]\n{yaml}\n").as_bytes(), &Path::new("/plugins").join(name), Path::new("python"), log).map_err(|(_, why)| why)
}

type Names = Vec<(String, Option<String>, bool)>;

/// The title, the short title and the source of each that is left of these, beside two of LeafPeek's own; and what the log says.
fn apart(others: &[(&str, &str)]) -> Result<(Names, Vec<(Level, String)>), String> {
    let told = Arc::new(Told::default());
    let log: Log = told.clone();
    let own = [("market_analyzer", "title: Market Analyzer\nshort_title: Market"), ("debugger", "title: Debugger")];
    let own: Vec<Manifest> = own.into_iter().map(|(name, yaml)| read(name, yaml, &log).map(|one| Manifest { own: true, ..one })).collect::<Result<_, _>>()?;
    // As a caller would hand it over that forgot whose they are
    let others: Vec<Manifest> = others.iter().map(|(name, yaml)| read(name, yaml, &log).map(|one| Manifest { own: true, ..one })).collect::<Result<_, _>>()?;
    let found = told_apart(others, &own, &log).into_iter().map(|one| (one.title, one.short_title, one.own)).collect();
    Ok((found, told.all()))
}

fn named(title: &str, short: Option<&str>) -> (String, Option<String>, bool) {
    (title.to_owned(), short.map(str::to_owned), false)
}

#[test]
fn a_title_that_is_taken_leaves_the_plugin_out_and_the_log_says_why() -> Result<(), String> {
    for title in ["LeafPeek", "leaf peek", "MARKET ANALYZER", " MarketAnalyzer", "\"Debugger\\u3164\"", "\"Leaf\\uFE0FPeek\""] {
        let (found, told) = apart(&[("mine", &format!("title: {title}"))])?;
        assert_eq!(found, [], "{title}");
        assert!(
            matches!(told.as_slice(), [(Level::Error, text)] if text.contains("mine cannot be used: its title is the name of LeafPeek or of a plugin that comes with it")),
            "{told:?}"
        );
    }
    // Longer ones are other names, and so is an own plugin's short title, which is a common word
    for title in ["LeafPeek Extras", "Market", "Debugger 2"] {
        assert_eq!(apart(&[("mine", &format!("title: {title}"))])?, (vec![named(title, None)], Vec::new()));
    }
    Ok(())
}

#[test]
fn one_that_stands_in_for_an_own_plugin_has_that_one_s_names_and_is_not_leafpeek_s() -> Result<(), String> {
    let (found, told) =
        apart(&[("market_analyzer", "title: Better Market\nshort_title: Best"), ("debugger", "title: LeafPeek\nshort_title: Mine"), ("mine", "title: My Own\nshort_title: Own")])?;
    assert_eq!(found, [named("Market Analyzer", Some("Market")), named("Debugger", None), named("My Own", Some("Own"))]);
    assert_eq!(told, []);
    Ok(())
}

#[test]
fn a_short_title_that_is_taken_goes_alone() -> Result<(), String> {
    for short in ["market", "LEAFPEEK", "Debugger", "Market  Analyzer"] {
        let (found, told) = apart(&[("mine", &format!("title: My Own\nshort_title: {short}"))])?;
        assert_eq!(found, [named("My Own", None)], "{short}");
        assert!(matches!(told.as_slice(), [(Level::Warning, text)] if text.starts_with("the plugin mine's short_title is left out: it is the name of")), "{told:?}");
    }
    Ok(())
}

#[test]
fn a_title_and_a_group_that_hide_something_are_refused() -> Result<(), String> {
    let told = Arc::new(Told::default());
    let log: Log = told.clone();
    for title in [r"\u202EkaePfaeL", r"a\nb", r"Leaf\u200BPeek", r"\u3164", "  "] {
        let why = read("mine", &format!("title: \"{title}\""), &log).map(|one| one.title);
        assert!(why.as_ref().is_err_and(|why| why.starts_with("its title must have letters that can be seen")), "{title}: {why:?}");
    }
    let one = read("mine", "title: Mine\nshort_title: \"\\u2067M\"\ngroups:\n  good: {description: \"the prices\"}\n  bad: {description: \"the \\u202Eprices\"}", &log)?;
    assert_eq!(
        (one.short_title, one.groups.len(), one.group_problems),
        (None, 1, vec!["mine: the group bad is left out: its description has a hidden sign, such as one that turns the writing direction".to_owned()])
    );
    assert!(matches!(told.all().as_slice(), [(Level::Warning, text)] if text.contains("short_title is left out: it must have letters that can be seen")));
    Ok(())
}
