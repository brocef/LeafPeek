//! The words of `leafpeek/reasons.yaml`, which the build script turns into constants, and how they fit a part.

/// The words for one kind of part that does not read. What each is for stands at the top of `reasons.yaml`.
pub(super) struct Words {
    pub(super) part: &'static str,
    pub(super) codes: &'static [&'static str],
    /// Only for a part with this fact.
    pub(super) with: Option<&'static str>,
    pub(super) say: &'static str,
    pub(super) many: Option<&'static str>,
    pub(super) todo: &'static str,
    pub(super) short: Option<&'static str>,
    pub(super) short_many: Option<&'static str>,
    /// For how many seconds it must have been so.
    pub(super) holds: f64,
}

pub(super) struct PanelWords {
    pub(super) panel: &'static str,
    pub(super) title: &'static str,
    /// What is said while nothing of it fails, by what was read.
    pub(super) reads: &'static [(&'static str, &'static str)],
    /// LeafPeek's own reader of it, for which alone the words are.
    pub(super) reader: &'static str,
    pub(super) parts: &'static [Words],
}

include!(concat!(env!("OUT_DIR"), "/words.rs"));

/// Seconds for which anything must hold before it is said, unless its words say otherwise.
pub(super) const HOLDS: f64 = 1.0;

pub(super) fn of(panel: &str) -> Option<&'static PanelWords> {
    PANELS.iter().find(|one| one.panel == panel)
}

/// What a panel is called; one without words by its own name.
pub fn title_of(panel: &str) -> String {
    if let Some(words) = of(panel) {
        return words.title.to_string();
    }
    let name = panel.replace('_', " ");
    let mut letters = name.trim().chars();
    letters.next().map(|first| first.to_uppercase().chain(letters.flat_map(char::to_lowercase)).collect()).unwrap_or_default()
}

/// The words with each name in braces replaced by what it stands for. A name that stands for nothing stays, and so does one within what is put in.
pub(super) fn filled(words: &str, facts: &[(&str, String)]) -> String {
    let (mut made, mut rest) = (String::new(), words);
    while let Some((before, (name, after))) = rest.split_once('{').and_then(|(before, after)| Some((before, after.split_once('}')?))) {
        made.push_str(before);
        match facts.iter().find(|(known, _)| *known == name) {
            Some((_, value)) => made.push_str(value),
            None => made.extend(["{", name, "}"]),
        }
        rest = after;
    }
    made + rest
}
