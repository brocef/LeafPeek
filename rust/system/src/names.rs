//! What LeafPeek calls the systems, and a line for a system's terminal. Follows parts of `leafpeek/platform/__init__.py`.

/// The systems whose differences matter here. Python names them by what `platform.system()` says.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum System {
    Mac,
    Windows,
    /// Any other, such as a Linux server that runs `host-process`.
    Other,
}

impl System {
    /// The one that this program was built for.
    pub const HERE: Self = if cfg!(target_os = "macos") {
        Self::Mac
    } else if cfg!(windows) {
        Self::Windows
    } else {
        Self::Other
    };

    /// As a collection task's `platform` names it, or None for a system without a name there. Follows `here`.
    pub fn word(self) -> Option<&'static str> {
        match self {
            Self::Mac => Some("mac"),
            Self::Windows => Some("windows"),
            Self::Other => None,
        }
    }

    /// The short name: `word`, or the system's own name ("linux"). Follows `system_name`.
    pub fn name(self) -> &'static str {
        self.word().unwrap_or(std::env::consts::OS)
    }
}

/// These words as one line that a person can copy into the system's terminal, quoted as it reads them (PowerShell on Windows). `variables` are set for
/// that command alone. Follows `command_line`, with the same limits: Windows PowerShell 5.1 passes on some odd words wrongly, however they are quoted.
pub fn command_line(words: &[&str], variables: &[(&str, &str)], system: System) -> String {
    if system != System::Windows {
        let set = variables.iter().map(|(name, value)| format!("{name}={}", shell_quoted(value)));
        return set.chain([words.iter().map(|word| shell_quoted(word)).collect::<Vec<_>>().join(" ")]).collect::<Vec<_>>().join(" ");
    }
    // A plain word stays as it is. "&" runs a program whose path is quoted.
    let word = |word: &&str| if is_plain(word) { (*word).to_owned() } else { powershell_quoted(word) };
    let line = std::iter::once("&".to_owned()).chain(words.iter().map(word)).collect::<Vec<_>>().join(" ");
    if variables.is_empty() {
        return line;
    }
    // PowerShell sets a variable for the whole window, so the line puts back what was there, also when the command is stopped with Ctrl+C.
    let kept: String = variables.iter().map(|(name, _)| format!("$old_{name} = $env:{name}; ")).collect();
    let given: String = variables.iter().map(|(name, value)| format!("$env:{name} = {}; ", powershell_quoted(value))).collect();
    let back = variables.iter().map(|(name, _)| format!("$env:{name} = $old_{name}")).collect::<Vec<_>>().join("; ");
    format!("{kept}try {{ {given}{line} }} finally {{ {back} }}")
}

/// As Python's `shlex.quote`.
fn shell_quoted(text: &str) -> String {
    let safe = |letter: char| letter.is_ascii_alphanumeric() || "_@%+=:,./-".contains(letter);
    if !text.is_empty() && text.chars().all(safe) { text.to_owned() } else { format!("'{}'", text.replace('\'', "'\"'\"'")) }
}

/// Nothing is expanded between single quotes. PowerShell takes the curly ones for them too, so each of them is doubled.
fn powershell_quoted(text: &str) -> String {
    let mut quoted = String::from("'");
    for letter in text.chars() {
        quoted.push(letter);
        if matches!(letter, '\'' | '\u{2018}' | '\u{2019}' | '\u{201a}' | '\u{201b}') {
            quoted.push(letter);
        }
    }
    quoted.push('\'');
    quoted
}

/// At most two hyphens, a letter, then letters, digits, `_` and `-`.
fn is_plain(word: &str) -> bool {
    let rest = word.strip_prefix('-').unwrap_or(word);
    let rest = rest.strip_prefix('-').unwrap_or(rest);
    rest.starts_with(|first: char| first.is_ascii_alphabetic()) && rest.chars().all(|letter| letter.is_ascii_alphanumeric() || matches!(letter, '_' | '-'))
}
