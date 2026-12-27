//! The event `whereabouts_changed` in words. Follows `leafpeek/helpers/whereabouts.py`.

/// What changed, from the event's world (`server`) and channel. `world` is the one that was known before it: one that stayed is not named again.
pub fn said(server: Option<&str>, channel: Option<i64>, world: Option<&str>) -> String {
    match (server, channel) {
        (None, _) => "the world is not known any more".to_owned(), // and with it the channel
        (Some(server), None) if Some(server) != world => format!("world {server}"),
        (Some(server), Some(channel)) if Some(server) != world => format!("world {server}, channel {channel}"),
        (_, None) => "the channel is not known any more".to_owned(),
        (_, Some(channel)) => format!("channel {channel}"),
    }
}
