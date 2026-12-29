//! The game's window "Character Info", beside a player's shop whose seller's name does not read. Python has no such value.

use serde::Serialize;

use crate::record::{Word, record};

/// The window is open. While it is not, there is no such value.
#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct CharacterInfo {
    /// The name of the shop's seller, where the window proves it: only with `answer` "same". The name of any other player stays in the reader.
    pub seller: Option<String>,
    /// "same", the shop is this player's; "other", it is another one's; "not_enough", too little is seen of the name in the two windows to tell; "in_part", only a part of
    /// the window is seen, or there are two, so nothing in it is read.
    pub answer: Word,
}

record!(CharacterInfo { seller, answer });
