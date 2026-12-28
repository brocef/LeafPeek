//! What each button of the settings window opens: a place on this computer, or a sentence that says where the thing is. Follows `leafpeek/host/targets.py`,
//! and `where` in `leafpeek/host/logs.py`.

use std::path::{Component, Path};

use files::Files;
use python::json::repr_text;
use system::Place;
use system::desktop::Target;

use crate::core::Host;
use crate::plugins::CORE;

/// Every "Report issue", for the core and for every plugin.
pub const ISSUES: &str = "https://github.com/brocef/LeafPeek/issues";
pub const LOGS_ELSEWHERE: &str = "The logs are on the computer that runs LeafPeek's core.";
const SETTINGS_ELSEWHERE: &str = "The settings are on the computer that runs LeafPeek's core.";
const CAPTURES_ELSEWHERE: &str = "The captures are on the computer that runs LeafPeek's core.";
const SETTINGS_ON_PAGE: &str = "The settings are on LeafPeek's page in your browser, under Settings.";
const LOG_ON_PAGE: &str = "LeafPeek's log is on its page in your browser: Save the log.";
/// Said only if asked: without pictures the window has no button for it.
const NO_CAPTURES: &str = "LeafPeek's page in your browser keeps no captures.";
/// Said only if asked: without an address the window has no button for it.
const NO_PAGE: &str = "LeafPeek's web page is not on this computer.";

/// What to open, or a sentence to show instead.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Answer {
    Open(Target),
    Say(&'static str),
}

/// Where the core runs that a settings window belongs to.
pub enum Targets<'a> {
    /// In this program (`leafpeek run`), with the address its web page is served at, or "", and how a path is written for the player (`~/…`).
    Local { host: &'a Host, page: &'a str, files: &'a dyn Files, shown: &'a dyn Fn(&Path) -> String },
    /// On another computer (`leafpeek overlay`), whose paths are never seen: only the web address opens.
    Remote,
    /// In a page of the player's browser (`leafpeek overlay --page`). The page is named and not opened: that would make a second tab, in which no game is
    /// shared and so no setting shows.
    Page,
}

impl Targets<'_> {
    pub fn local(&self) -> bool {
        matches!(self, Self::Local { .. })
    }

    /// For the button `what` ("configure", "logs", "screenshots", "report" or "page") of `owner`, "core" or a plugin's name. The error is a mistake of the
    /// caller: there is no such button or owner.
    pub fn of(&self, what: &str, owner: &str) -> Result<Answer, String> {
        let say = |here: &'static str, page: &'static str| Answer::Say(if matches!(self, Self::Page) { page } else { here });
        Ok(match (what, self) {
            ("page", Self::Local { page, .. }) if !page.is_empty() => Answer::Open(Target::new(Place::Web, *page)),
            ("page", _) => Answer::Say(NO_PAGE),
            ("report", _) => Answer::Open(Target::new(Place::Web, ISSUES)),
            ("configure", Self::Local { host, shown, .. }) => {
                let file = host.settings_file(owner).ok_or_else(|| format!("there are no settings of {}", repr_text(owner)))?;
                let missing = format!("{} does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot", shown(file));
                Answer::Open(Target { missing, ..Target::new(Place::Edit, file.to_string_lossy()) })
            }
            ("logs", Self::Local { host, files, .. }) => Answer::Open(log_of(host, *files, owner)?),
            // Captures are recordings named capture-… there
            ("screenshots", Self::Local { host, .. }) => Answer::Open(Target { make: true, ..Target::new(Place::Folder, host.folder().join("recordings").to_string_lossy()) }),
            ("configure", _) => say(SETTINGS_ELSEWHERE, SETTINGS_ON_PAGE),
            ("logs", _) => say(LOGS_ELSEWHERE, LOG_ON_PAGE),
            ("screenshots", _) => say(CAPTURES_ELSEWHERE, NO_CAPTURES),
            _ => return Err(format!("there is no button {}", repr_text(what))),
        })
    }
}

/// The owner's log, or the logs folder while the log does not exist yet. The name becomes part of a path, and `../../other` would lead out of the logs
/// folder. A colon misleads on Windows: `c:x` is only `x` there, and `x:y` names a second content of the file `x`. Follows `logs.where`.
fn log_of(host: &Host, files: &dyn Files, owner: &str) -> Result<Target, String> {
    let folder = host.folder().join("logs");
    let file = if owner == CORE {
        folder.join("core.log")
    } else {
        let mut parts = Path::new(owner).components();
        let plain = matches!((parts.next(), parts.next()), (Some(Component::Normal(name)), None) if name == owner);
        if !plain || owner.contains(':') {
            return Err(format!("{} is not the name of a plugin", repr_text(owner)));
        }
        folder.join("plugins").join(format!("{owner}.log"))
    };
    Ok(match (files.is_file(&file), files.exists(&file)) {
        (true, _) => Target::new(Place::Show, file.to_string_lossy()),
        (false, true) => Target::new(Place::Folder, file.to_string_lossy()),
        (false, false) => Target::new(Place::Folder, folder.to_string_lossy()),
    })
}
