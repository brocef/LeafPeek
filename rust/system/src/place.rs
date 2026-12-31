//! What a button of the settings window opens on this computer. Here it is only named. The program `leafpeek` opens it with its module `desktop`, and the overlay's own
//! program opens nothing but two addresses.

use crate::Place;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Target {
    pub place: Place,
    /// A whole path, or the address.
    pub at: String,
    /// What to say when the file or folder is not there; empty for "<path> does not exist".
    pub missing: String,
    /// A folder of LeafPeek's own, which is made first.
    pub make: bool,
}

impl Target {
    pub fn new(place: Place, at: impl Into<String>) -> Self {
        Self { place, at: at.into(), missing: String::new(), make: false }
    }
}
