//! The window "Change Channel". Follows `ChannelWindow` in `leafpeek/builtin/change_channel.py`.

use serde::Serialize;

use crate::record::record;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct ChannelWindow {
    pub server: &'static str,
    /// The one the character is on, not one that was clicked.
    pub channel: i64,
}

record!(ChannelWindow { server, channel });
