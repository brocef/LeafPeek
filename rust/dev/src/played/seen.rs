//! What the core makes of a picture: the values with the time at which each was last read, whether the picture still shows them, and the events. The engine's own
//! `GameState` and the helpers' own code say so, from what a made-up picture shows. So no state and no event in the books is one that a host never sends.

use std::collections::{BTreeMap, BTreeSet};

use engine::helping::Running;
use engine::state::{Beside, GameState};
use engine::{CaptureReason, GameWindow, Log};
use picture::LetterSet;
use reader::analysis::ALL;
use system::{Rect, Size};
use types::{Accepted, ChannelWindow, Data, Event, Reading, Snapshot, Value};

/// The game's window in every run.
pub const SIZE: (u32, u32) = (1366, 768);

/// The world and the channel, as the core knows them (`engine::whereabouts`). They are read before play, or in the window "Change Channel", and only kept in
/// play: so the world never counts as visible, and the channel only while that window shows it.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Whereabouts {
    pub server: Option<String>,
    pub channel: Option<i64>,
    /// The window "Change Channel" is in the picture and shows them.
    pub in_window: bool,
    /// Since when the character has been on this channel for certain. None for one that was chosen at login.
    pub since: Option<f64>,
}

#[derive(Default)]
struct Known {
    at: Whereabouts,
    server_at: f64,
    channel_at: f64,
}

/// What of a picture the core goes by.
#[derive(Debug, Clone, Default)]
pub struct Looked {
    pub readings: BTreeMap<&'static str, Value>,
    /// The values that were not looked for in this picture. They stay as they are, and count as visible with the time of before.
    pub unseen: BTreeSet<&'static str>,
    /// A browser sent the last picture once more.
    pub again: bool,
}

pub struct Core {
    game: GameState,
    helpers: Running,
    known: Known,
}

fn window() -> GameWindow {
    let (width, height) = SIZE;
    let screen = Rect { x: 0.0, y: 0.0, width: f64::from(width), height: f64::from(height) };
    GameWindow { id: 1, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing: Size { width, height }, frame: None }
}

impl Core {
    /// As LeafPeek starts, with nothing known.
    pub fn new() -> Result<Self, String> {
        let asked: Vec<&str> = helpers::BUILT_IN.iter().map(|kind| kind.name).collect();
        Ok(Self { game: GameState::new(ALL), helpers: Running::new(helpers::BUILT_IN, &asked, Log::default())?, known: Known::default() })
    }

    /// A picture that was taken at this time, and the events that it brings.
    pub fn picture(&mut self, time: f64, looked: &Looked, at: &Whereabouts) -> Vec<Event> {
        let mut readings: BTreeMap<_, _> = looked.readings.iter().map(|(name, value)| (*name, Reading::of(value.clone()))).collect();
        if let (true, Some(server), Some(channel)) = (at.in_window, &at.server, at.channel) {
            let shown = ChannelWindow { server: server.clone().into(), channel };
            readings.insert("channel_window", Reading::of(Value::ChannelWindow(shown)));
        }
        let mut events = self.game.observe(time, &window(), &readings, Beside { again: looked.again, unseen: Some(&looked.unseen), unneeded: None });
        events.extend(self.place(time, at));
        events.extend(self.helpers.run(&mut self.game, time, &events, LetterSet::Crossover, false));
        events
    }

    /// No picture came, for this reason.
    pub fn nothing(&mut self, time: f64, reason: CaptureReason) -> Vec<Event> {
        let mut events = self.game.no_picture(time, reason);
        if reason == CaptureReason::WindowGone {
            let gone = Whereabouts::default();
            events.extend(self.place(time, &gone));
        }
        self.known.at.in_window = false;
        events.extend(self.helpers.run(&mut self.game, time, &events, LetterSet::Crossover, false));
        events
    }

    /// Follows `Engine::place`: the change is told, whatever made it known.
    fn place(&mut self, time: f64, at: &Whereabouts) -> Option<Event> {
        let before = std::mem::replace(&mut self.known.at, at.clone());
        if at.server != before.server || at.in_window {
            self.known.server_at = time;
        }
        if at.channel != before.channel || at.in_window {
            self.known.channel_at = time;
        }
        ((&before.server, before.channel) != (&at.server, at.channel)).then(|| {
            let since = at.channel.and(at.since);
            self.game.make("whereabouts_changed", time, false, [("server", at.server.clone().into()), ("channel", at.channel.into()), ("since", since.into())])
        })
    }

    /// An event of a picture of which no state was sent: a host that is slower than the pictures sends the newest state alone, and every event.
    pub fn told(&mut self, kind: &'static str, time: f64, data: Vec<(&'static str, Data)>) -> Event {
        self.game.make(kind, time, true, data)
    }

    /// Follows `Engine::values`.
    pub fn values(&self) -> Snapshot {
        let (mut values, known) = (self.game.snapshot(), &self.known);
        if let Some(server) = &known.at.server {
            values.0.push(("server", Accepted { value: Some(Value::Text(server.clone())), read_at: known.server_at, visible: false }));
        }
        if let Some(channel) = known.at.channel {
            values.0.push(("channel", Accepted { value: Some(Value::Whole(channel)), read_at: known.channel_at, visible: known.at.in_window }));
        }
        values
    }
}
