//! What each button of the settings window opens: a place on this computer, or a sentence that says where the thing is. Follows `leafpeek/host/targets.py`,
//! and `where` in `leafpeek/host/logs.py`.

use std::path::{Component, Path};

use files::Files;
use python::json::repr_text;
use system::Place;
use system::place::Target;

use crate::core::Host;
use crate::plugins::CORE;

pub use screen::{Answer, ISSUES};

/// Said only if asked: without an address the window has no button for it.
const NO_PAGE: &str = "LeafPeek's web page is not on this computer.";

/// What the buttons of a settings window open whose core runs in this program (`leafpeek run`). The overlay's own program, whose core is a page in the browser, has its
/// own answers (`rust/overlay-program/src/opens.rs`).
pub struct Targets<'a> {
    pub host: &'a Host,
    /// The address that the web page is served at, or "".
    pub page: &'a str,
    pub files: &'a dyn Files,
    /// How a path is written for the player (`~/…`).
    pub shown: &'a dyn Fn(&Path) -> String,
}

impl Targets<'_> {
    /// For the button `what` ("configure", "logs", "screenshots", "report" or "page") of `owner`, "core" or a plugin's name. The error is a mistake of the
    /// caller: there is no such button or owner.
    pub fn of(&self, what: &str, owner: &str) -> Result<Answer, String> {
        Ok(match what {
            "page" if !self.page.is_empty() => Answer::Open(Target::new(Place::Web, self.page)),
            "page" => Answer::Say(NO_PAGE),
            "report" => Answer::Open(Target::new(Place::Web, ISSUES)),
            "configure" => {
                let file = self.host.settings_file(owner).ok_or_else(|| format!("there are no settings of {}", repr_text(owner)))?;
                let missing = format!("{} does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot", (self.shown)(&file));
                Answer::Open(Target { missing, ..Target::new(Place::Edit, file.to_string_lossy()) })
            }
            "logs" => Answer::Open(log_of(self.host, self.files, owner)?),
            // Captures are recordings named capture-… there
            "screenshots" => Answer::Open(Target { make: true, ..Target::new(Place::Folder, self.host.folder().join("recordings").to_string_lossy()) }),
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
