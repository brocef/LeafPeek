//! The window "Change Channel". Follows `ChannelWindow` in `leafpeek/builtin/change_channel.py`.

use serde::Serialize;

use crate::record::{Word, record};

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct ChannelWindow {
    pub server: Word,
    /// The one the character is on, not one that was clicked.
    pub channel: i64,
}

record!(ChannelWindow { server, channel });
