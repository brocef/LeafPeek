//! Opening a place on a Mac: all with the program `open`, whose exit code and first line say what went wrong. Follows `leafpeek/platform/mac/desktop.py`.

use system::{Child, CommandLine, OpenError, Opener, Place, Started};

pub struct MacOpener;

/// The words of the command for a place.
pub fn command(place: Place, at: &str) -> Vec<&str> {
    match place {
        Place::Show => vec!["open", "-R", at],
        Place::Edit => vec!["open", "-t", at],
        Place::Folder | Place::Web => vec!["open", at],
    }
}

impl Opener for MacOpener {
    fn open(&self, place: Place, at: &str, start: &mut dyn FnMut(CommandLine) -> Result<Box<dyn Child>, OpenError>) -> Result<Option<Started>, OpenError> {
        Ok(Some(Started { process: start(CommandLine::words(command(place, at)))?, checked: true }))
    }
}
