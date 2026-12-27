//! What the game's window "Change Channel" shows. Follows `ChannelWindow` in `leafpeek/builtin/change_channel.py`.

use serde::Serialize;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct ChannelWindow {
    pub server: &'static str,
    /// The one the character is on, not one that was clicked.
    pub channel: i64,
}
