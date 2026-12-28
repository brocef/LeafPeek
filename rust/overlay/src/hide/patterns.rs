//! The search patterns of `leafpeek/host/hide.py`, word for word, each under Python's name for it.

use python::pattern::{Pattern, Unknown};

use super::written::way_patterns;
use super::{Folder, is_windows, within};

/// Before the first part, of either kind; of more, as quoting doubles them, the last ones are enough.
const SLASHES: &str = r"(?:[\\/]{1,4}|(?:%2F|%5C){1,2})";
/// Between two parts: any number, since each time a text is quoted a Windows path's are doubled. It gives back what it took (no `++`): a name that begins with a
/// letter in code has backslashes of its own (`D:\\\xc9mile`). A letter stands before it, so the time stays in proportion to the text.
const BETWEEN: &str = r"(?:[\\/]+|(?:%2F|%5C)+)";
const WEB: &str = r"(?:https?|wss?)";
/// What can stand before a path. Not a letter (`HP/MP`, a longer path) or a sign that a path before it goes on, but a program's option (`-I/opt`), and what only
/// looks like a letter or such a sign (`after_sign`): a line break, a tab, a space or an emoji that quoting wrote out (`\n`, `\x1b`, `\u2028`, `%0A`), a colour
/// code, as itself or written out, and a way up (`..`).
const OPTION: &str = r#"(?<=[\s'\"=(\[,]-[A-Za-z])"#;
const ESCAPES: &str =
    r"(?:0[0-3][0-7]|x[01][0-9a-f]|x(?:7f|85|a0)|u(?:00[01][0-9a-f]|00(?:7f|85|a0)|2[0-9ab][0-9a-f]{2}|3000|d[89a-f][0-9a-f]{2}|feff)|U0001f[0-9a-f]{3}|[abefnrtv0])";
const BACKSLASH: &str = r"(?:\\|%5C)";
/// The same letters as the bytes that Python and an address write.
const BYTE: &str = r"(?:\\{1,8}x|%)";
/// Letters between two parts: 4 slashes, each an address's code three times over (`%25252F`).
pub(super) const SLASHES_LONGEST: usize = 28;
/// Letters that `mac` finds at most: its names, and 6 times slashes.
pub(super) const MAC_LONGEST: usize = 38 + 6 * SLASHES_LONGEST;
/// A folder ends where its last name does: `/data/17` is not found in `/data/170`, `/data/17.old`, `/data/17-old` or `/data/17(1)`. In an address the next value ends
/// it too (`/data/17&v=1`).
const AFTER: &str = r"(?=%2F|%5C|&[\w.%-]{1,40}=|(?!\.?[-+@#$&!=^~%{(\[]*\w))";
/// Windows' own form of a long path, `\\?\C:\…`; closed where it is used.
const LONG: &str = r"(?:[\\/]{2,8}\?[\\/]{1,4}";
const HEX: &str = "[0-9a-fA-F]";
/// A quote and the one that closes it.
const CLOSING: [(char, char); 6] = [('\'', '\''), ('"', '"'), ('`', '`'), ('“', '”'), ('‘', '’'), ('«', '»')];

fn before() -> String {
    format!(r"(?:(?<![\w.~])|{OPTION})")
}

fn after_sign() -> String {
    [
        format!(r"(?:(?:\x1b|%1b|{BACKSLASH}(?:x1b|u001b|033|e))(?:(?:\[|%5B)(?:[0-?]|%3B)*+[a-z]|(?:[()]|%2[89])[0-9a-z])"),
        format!(r"|{BACKSLASH}{ESCAPES}|%(?:[01][0-9a-f]|20|7f|c2%(?:85|a0))"),
        format!(r"|{BYTE}(?:e2{BYTE}[89a][0-9a-f]{BYTE}|e3{BYTE}80{BYTE}(?=80)|ef{BYTE}bb{BYTE}(?=bf)|f0{BYTE}9f{BYTE}[89ab][0-9a-f]{BYTE})[89ab][0-9a-f]|\.\.)"),
    ]
    .concat()
}

/// A word after a written-out line break or quote (`\nHP/MP`, `\"HP/MP`) is not a Windows path. Within a fixed number of letters, so that no text takes long.
fn not_a_word() -> String {
    format!(r#"(?!(?:\\{{1,8}}+(?:{ESCAPES}|['\"])[^\n\\/]{{0,60}}+){{1,8}}+/)"#)
}

fn not_an_address() -> String {
    ["http", "https", "ws", "wss"].map(|scheme| format!("(?<!{scheme}:)(?<!{scheme}:/)")).concat()
}

/// What a Mac can put before a path: the first two without changing its meaning, the third in the error of a library that cannot be loaded, which names each place
/// where it looked. There a link is also followed first, to `/private/…`.
fn mac() -> String {
    format!(r"(?:{SLASHES}(?:private|System{SLASHES}Volumes{SLASHES}(?:Data|Preboot{SLASHES}Cryptexes{SLASHES}OS(?:{SLASHES}private)?)))?")
}

/// The patterns that do not depend on the folders.
pub(super) struct Patterns {
    pub after: Pattern,
    /// The next address or path in a text, for step 2.
    pub next: Pattern,
    /// A quote with nothing but a word after it, up to the end.
    pub opened: Pattern,
    /// For each quote, what closes it. Not a quote inside a name, as in `o'neil/x`, nor one that Python escaped, `\'` (after `\\` it closes: a Windows folder's own
    /// last slash).
    pub closed: Vec<(char, Pattern)>,
    /// A path without quotes: a sign ends it unless a letter or slash follows.
    pub bare: Pattern,
    pub opencv: Pattern,
    /// In a pattern: backslashes, and a quote with those before it.
    pub escaped: Pattern,
    /// A path in a known folder, after step 1.
    pub named: Pattern,
    /// python3.14, Python314, cpython-314-darwin.so; and where only its number stands, cp314-win_amd64.pyd and config-3.14-darwin.
    pub python: Pattern,
    /// Codes that are decoded for a copy of the text: an address's, up to three times over (`%2F`, `%252F`, `%25252F`) ...
    pub in_address: Pattern,
    /// ... and those that JSON and Python write. Their codes of one letter (`\n`) are not decoded: `D:\\new` in JSON is a folder. `after_sign` knows them before a
    /// folder.
    pub in_json: Pattern,
}

impl Patterns {
    pub fn new() -> Result<Self, Unknown> {
        let any_case = |pattern: &str| Pattern::new(pattern, true);
        let exact = |pattern: &str| Pattern::new(pattern, false);
        let next = [
            format!(r"(?:{}(?P<sign>))?", after_sign()),
            // An address, or a name written by step 1.
            format!(r#"(?:(?P<kept>(?(sign)|(?<![\w+.-])){WEB}://[^\s'\"<>`|\\,;]*+|<(?:folder|python|plugins(?:\ \d+)?)>[\\/]*+)"#),
            // What is left of a path of which step 1 wrote the start by name (`~%20b/x`).
            r#"|(?P<path>(?<=[>~])%(?:25){0,2}(?!2F|5C|25)[0-9a-f]{2}(?=[^\s'\"<>|~\\/]*+[\\/])"#.to_string(),
            format!(r"|(?(sign)|(?:(?<![\w.~\\/])|{OPTION}))(?:~(?!\d)\w*+(?=[\\/])|[A-Za-z]:(?=[\\/])|{}(?=[\\/]++\S))))", not_a_word()),
        ];
        let closed = CLOSING.map(|(opening, closing)| Ok((opening, exact(&format!(r"(?<!(?<!\\)\\){closing}(?![\w\\/])|\n"))?)));
        Ok(Self {
            after: any_case(AFTER)?,
            next: any_case(&next.concat())?,
            opened: exact(r#"(['\"`“‘«])[^\s'\"`“‘«]*\Z"#)?,
            closed: closed.into_iter().collect::<Result<_, Unknown>>()?,
            bare: exact(r#"(?:[^\s<>|'\"`”’»,;()\[\]{}]|['\"`”’»,;()\[\]{}](?=[\w\\/]))*+"#)?,
            opencv: exact(r"OpenCV\(\d[^)\s]{0,40}\)")?,
            escaped: exact(r#"(?:\\\\)*(['\"])|(?:\\\\)+"#)?,
            named: any_case(r#"(?:<(?:folder|python|plugins(?: \d+)?)>|\bleafpeek|~)(?:[\\/]|%2F|%5C)[^\s'\"<>|,;()]*+"#)?,
            python: any_case(r"(python)[@-]?\d[\w.-]*+|\b(cp(?=3\d)|config(?=-3\.))-?[\d.]++-[\w.-]*+")?,
            in_address: any_case(r"(?:%(?:25){0,2}[0-9a-f]{2})+")?,
            in_json: exact(&format!(
                r"(?P<bytes>(?:\\{{1,8}}+x{HEX}{{2}})+)|\\{{1,8}}+u(?P<high>[dD][89abAB]{HEX}{{2}})\\{{1,8}}+u(?P<low>[dD][c-fC-F]{HEX}{{2}})|\\{{1,8}}+(?:u(?P<short>{HEX}{{4}})|U(?P<long>00(?:0{HEX}|10){HEX}{{4}})|0(?P<octal>[0-7]{{2}}))"
            ))?,
        })
    }

    pub fn by_name(&self) -> Vec<(String, &Pattern)> {
        let named = [
            ("_AFTER", &self.after),
            ("_NEXT", &self.next),
            ("_OPENED", &self.opened),
            ("_BARE", &self.bare),
            ("_OPENCV", &self.opencv),
            ("_ESCAPED", &self.escaped),
            ("_NAMED", &self.named),
            ("_PYTHON", &self.python),
            ("_IN_ADDRESS", &self.in_address),
            ("_IN_JSON", &self.in_json),
        ];
        let closed = self.closed.iter().map(|(opening, closed)| (format!("_CLOSED {opening}"), closed));
        named.into_iter().map(|(name, pattern)| (name.to_string(), pattern)).chain(closed).collect()
    }
}

/// All known folders as one pattern, with a group for each; None when there are none.
pub(super) fn known_folders(known: &[Folder], homes: &[Vec<String>], patterns: &Patterns) -> Result<Option<Pattern>, Unknown> {
    if known.is_empty() {
        return Ok(None);
    }
    let written = |parts: &[String]| parts.iter().map(|part| way_patterns(part, &patterns.escaped)).collect::<Vec<_>>().join(BETWEEN);
    let groups: Vec<String> = known
        .iter()
        .map(|Folder { parts, place, .. }| {
            let mut forms = vec![match parts.split_first() {
                Some((disk, rest)) if disk.ends_with(':') && is_windows(place) => {
                    format!(r"{LONG})?{}(?::|%3A){BETWEEN}{}", python::start(disk, 1), written(rest))
                }
                _ if is_windows(place) => format!(r"{LONG}UNC)?{SLASHES}{}", written(parts)),
                _ => format!("{}{SLASHES}{}", mac(), written(parts)),
            }];
            for home in homes {
                if let (Some(rest), Some(name)) = (within(parts, home), home.last()) {
                    forms.push(format!("~(?:{})?{BETWEEN}{}", super::written::escaped(name), written(rest)));
                }
            }
            format!("({})", forms.join("|"))
        })
        .collect();
    let pattern = format!(r"(?:(?=[\\/~%]|[A-Za-z](?::|%3A)){}|(?P<sign>{})){}(?:{}){AFTER}", before(), after_sign(), not_an_address(), groups.join("|"));
    Pattern::new(&pattern, true).map(Some)
}
