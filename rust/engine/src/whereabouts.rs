//! The world and the channel the character is on, as chosen on the screens before play or read from the game's window "Change Channel", and how long that
//! is known. Follows `leafpeek/engine/whereabouts.py`, where the measurements behind the times are told.

use picture::{Area, Pixels, grey};
use reader::analysis::Parts;
use reader::world_channel::{Screen, Seen, box_over};
use types::ChannelWindow;

use crate::observation::{CaptureReason, Observation};

// Seconds between the last picture of the channels and the first one of the characters, within which the player cannot have chosen anything else: for the
// world and for the channel when the box "Connecting to server" was there, and without it.
const WITH_BOX: f64 = 1.25;
const CHANNEL_WITH_BOX: f64 = 0.6;
const WITHOUT_BOX: f64 = 0.35;
/// Seconds without a picture, but for a minimized window, after which the channel may be another one.
const NO_PICTURES: f64 = 1.25;
/// Seconds since the game was last seen, if pictures were missing, after which the world may be another one.
const NO_PICTURES_WORLD: f64 = 5.0;
/// The same from a screen before play, in pictures that show nothing known. It ends the channel too when play is not seen to begin.
const UNKNOWN_WORLD: f64 = 2.5;
/// Seconds before play with the same picture sent again, for the channel and the ring.
const NOTHING_NEW: f64 = 1.75;
/// New pictures in a row that must show the same, where nothing else confirms it.
const TWICE: u32 = 2;
// In play. A change of channel turns the screen dark for longer than any of these times.
/// Seconds between two looks, within which no change can have passed unseen.
const BETWEEN_LOOKS: f64 = 1.25;
/// Seconds since the game was last seen bright: within them a change is not over.
const WITHOUT_GAME: f64 = 1.5;
/// Seconds between two bright looks, within which the first one's map name counts for the second.
const JUST_BEFORE: f64 = 0.5;
// The screen is dark, on the way to another map or channel, when fewer than `WHITES` pixels of the rows with the status bar are as bright as `WHITE`.
const BAR_ROWS: usize = 60;
const WHITE: u8 = 240;
const WHITES: usize = 50;

/// Whether this picture shows the game as in play, and not dark. None when the status bar's place was not sent, as the rest of such a picture is black.
pub fn bright(pixels: &Pixels, parts: Option<&Parts>) -> Option<bool> {
    let places = parts.and_then(|parts| parts.places.as_ref());
    let (height, width) = (pixels.height(), pixels.width());
    if height == 0 || width == 0 || places.is_some_and(|places| !places.iter().any(|(name, _)| *name == "status_bar")) {
        return None;
    }
    let (rows, step) = if height >= 1440 { (2 * BAR_ROWS, 2) } else { (BAR_ROWS, 1) };
    let bar = grey(pixels.view().cut(Area { top: height.saturating_sub(rows), left: 0, height: rows, width }));
    let white = bar.view().rows().step_by(step).flat_map(|row| row.iter().step_by(step)).filter(|pixel| pixel[0] >= WHITE).count();
    Some(white >= WHITES)
}

/// The street and the name of a map.
pub type MapName = (String, String);

/// What a new picture shows of play. One sent again is no look, nor one without the status bar's place. Follows `Look`.
#[derive(Debug, Clone, PartialEq)]
pub struct InPlay {
    pub bright: bool,
    /// On the minimap; None when it was not read.
    pub map: Option<MapName>,
    pub window: Option<ChannelWindow>,
}

/// What an observation shows, beside the observation itself.
#[derive(Debug, Clone, Default)]
pub struct Shows {
    /// The screen before play; None when it is none.
    pub screen: Option<Seen>,
    /// The status bar was found.
    pub game: bool,
    /// The screens before play would be recognised in a picture of this size. One of another size counts as none, since on a Mac a window has such sizes
    /// while it is being minimized.
    pub known: bool,
    /// A picture of this size is taken to be the game at its own size. Otherwise the game may be drawn at another size in it, where those screens would
    /// not be recognised.
    pub fills: bool,
    /// None when the picture is no look.
    pub play: Option<InPlay>,
    /// It shows the Cash Shop, from which no other world can be entered.
    pub cash_shop: bool,
}

/// What the player is choosing on the screen of the channels. It is only a choice while they are in sight.
#[derive(Default)]
struct Choice {
    world: Option<&'static str>,
    /// New pictures in a row that showed it.
    worlds: u32,
    ring: Option<i64>,
    rings: u32,
    /// The ring was seen together with the box, or in enough new pictures.
    sure: bool,
    /// The last picture of the channels showed the box, and not over a part of the ring.
    with_box: bool,
    /// When that one was taken.
    last: f64,
    /// The channels' scroll is gone, and it went in time.
    gone: bool,
}

/// The channel in play.
#[derive(Default)]
struct Play {
    /// When there last was a look; None until the game was seen bright.
    looked_at: Option<f64>,
    /// When the game was last seen bright.
    bright_at: f64,
    /// It was dark since.
    dark: bool,
    /// The map's name in the last bright picture before that.
    map: Option<MapName>,
    /// The name that the last look itself showed, if it was bright.
    read_map: Option<MapName>,
    /// What the last look read in the window "Change Channel".
    in_window: Option<ChannelWindow>,
    /// When the channel can last have changed, also while it is not known.
    since: Option<f64>,
}

/// What is forgotten with the game's window, or with the login.
#[derive(Default)]
struct Known {
    server: Option<types::Word>,
    channel: Option<i64>,
    read_at: f64,
    channel_at: f64,
    in_window: bool,
    play: Play,
    /// The characters' screen is in sight since the picture that made the world known.
    at_characters: bool,
    /// The game was seen, and no screen before play since.
    playing: bool,
    /// When the game was last seen, moved on by the time the window was minimized.
    game_at: f64,
    /// Since then no pictures came for longer than `NO_PICTURES`.
    missed: bool,
    choice: Choice,
}

/// Kept by the engine, which tells it each observation. It has no clock of its own.
///
/// A wrong world or channel is worse than none, so whatever leaves room for another choice drops it. A change of character leads from the game to the
/// characters without the channels, so the world stays then, if pictures came all the while. In play the channel has rules of its own (`follow`): it
/// stays only while no change can have happened.
#[derive(Default)]
pub struct Whereabouts {
    /// Two new pictures in a row must read the same in the window "Change Channel", as where colours are not exact.
    twice: bool,
    /// The number of the game's window.
    window: Option<u64>,
    /// When there last was a picture that could show these screens or the game, or a minimized window.
    pictures_until: Option<f64>,
    /// As `pictures_until`, but a picture sent again does not count.
    new_at: f64,
    /// When a screen before play was last seen, moved on by the time the window was minimized.
    screen_at: f64,
    /// When the game, its Cash Shop or a screen before play was last seen, moved on likewise.
    told_at: f64,
    now: Known,
}

impl Whereabouts {
    pub fn new(twice: bool) -> Self {
        Self { twice, ..Self::default() }
    }

    pub fn server(&self) -> Option<types::Word> {
        self.now.server.clone()
    }

    pub fn channel(&self) -> Option<i64> {
        self.now.channel
    }

    /// When the last picture that showed the world was taken.
    pub fn read_at(&self) -> f64 {
        self.now.read_at
    }

    /// And the channel.
    pub fn channel_at(&self) -> f64 {
        self.now.channel_at
    }

    /// Whether the last picture showed the channel in the window "Change Channel".
    pub fn in_window(&self) -> bool {
        self.now.in_window
    }

    /// When the channel can last have changed in play, also while it is not known: whatever was seen from then on was on the channel that is read next.
    pub fn since(&self) -> Option<f64> {
        self.now.play.since
    }

    /// Takes an observation, and says whether a world was entered with it.
    pub fn see(&mut self, seen: &Observation, shows: &Shows) -> bool {
        let (time, whole) = (seen.time, seen.picture().is_some() && !seen.in_places());
        let window = seen.window().map(|window| window.id);
        if seen.reason() == Some(CaptureReason::WindowGone) || window.is_some() && window != self.window {
            (self.now, self.window, self.pictures_until) = (Known::default(), window, None);
        }
        let minimized = seen.reason() == Some(CaptureReason::Minimized);
        self.wait(seen, minimized || shows.known && (whole || shows.game), minimized, shows.known);
        self.follow(time, shows.play.as_ref().filter(|_| shows.known), shows.game);
        if seen.picture().is_none() || !shows.known {
            return false;
        }
        if shows.game || shows.screen.is_some() {
            self.told_at = time;
        }
        let now = &mut self.now;
        if shows.game {
            (now.at_characters, now.playing, now.game_at, now.missed) = (false, true, time, false);
            now.choice = Choice::default();
        } else if !whole {
            // only some places were sent, and these screens' are not among them
        } else if let Some(screen) = shows.screen {
            return self.before_play(seen, screen);
        } else {
            if !shows.fills {
                if !now.playing {
                    now.channel = None; // known from another size, and these pictures cannot tell whether it still holds
                }
                if time - self.told_at > if now.playing { NO_PICTURES_WORLD } else { UNKNOWN_WORLD } {
                    now.server = None;
                } else if shows.cash_shop && now.playing && !seen.again() {
                    self.told_at = time; // a share that stalls sends the shop for as long as it likes
                }
            }
            now.at_characters = false;
            now.choice = Choice::default();
        }
        false
    }

    /// One picture of the login, the channels or the characters.
    fn before_play(&mut self, seen: &Observation, shown: Seen) -> bool {
        self.screen_at = seen.time;
        let now = &mut self.now;
        if now.missed {
            now.server = None; // the way here from the game was not seen, and may have led over the login or the channels
        }
        if now.playing {
            now.channel = None; // the character may come back on another channel
        }
        now.playing = false;
        now.play = Play::default();
        match shown.screen {
            Some(Screen::Channels) => {
                (now.server, now.channel, now.at_characters) = (None, None, false);
                now.choice.choose(seen.time, seen.again(), shown);
            }
            Some(Screen::Characters) => return now.arrive(seen.time),
            Some(Screen::Login) => *now = Known::default(),
            // The sign is covered, or fades to black. No other world can be chosen without the scroll in sight, so what is known stays.
            None => now.choice = Choice::default(),
        }
        false
    }

    /// The channel in play, which begins with the first bright picture of the game. It ends when a change can have happened, and is read anew from the
    /// window.
    fn follow(&mut self, time: f64, look: Option<&InPlay>, game: bool) {
        let now = &mut self.now;
        now.in_window = false;
        let begun = now.play.looked_at;
        if begun.is_some_and(|looked| time - looked > BETWEEN_LOOKS || time - now.play.bright_at > WITHOUT_GAME) {
            (now.channel, now.play.since) = (None, Some(time));
        }
        let Some(look) = look.filter(|look| begun.is_some() || look.bright && game) else { return };
        let play = &mut now.play;
        let mut name = look.map.clone();
        if name.is_none() && begun.is_some_and(|looked| time - looked <= JUST_BEFORE) {
            name = play.read_map.clone(); // a fade that has just begun: still bright, but the name does not read any more
        }
        if begun.is_none() {
            play.since = Some(time);
        }
        play.looked_at = Some(time);
        let read = std::mem::replace(&mut play.in_window, look.window.clone());
        play.read_map = look.map.clone().filter(|_| look.bright); // never handed on further: a whole portal can hide between two looks
        if !look.bright {
            play.dark = true;
        } else if !game {
            if !play.dark {
                play.map = name; // something covers the status bar
            }
        } else {
            if play.dark && (play.map.is_none() || look.map.is_none() || look.map == play.map) {
                (now.channel, play.since) = (None, Some(time)); // a change of channel comes back to the same map
            }
            (play.bright_at, play.dark, play.map) = (time, false, name);
            if let Some(window) = look.window.clone().filter(|_| !self.twice || look.window == read) {
                if now.server.as_ref().is_some_and(|server| *server != window.server) || now.channel.is_some_and(|channel| channel != window.channel) {
                    play.since = Some(time); // what was known was wrong, so nobody knows when it changed
                }
                (now.server, now.channel, now.in_window) = (Some(window.server), Some(window.channel), true);
                (now.read_at, now.channel_at) = (time, time);
            }
        }
    }

    /// Ends what may have changed while no pictures came. `tells`: this observation says that nothing was chosen unnoticed until now.
    fn wait(&mut self, seen: &Observation, tells: bool, minimized: bool, known: bool) {
        let (time, now) = (seen.time, &mut self.now);
        let without = self.pictures_until.map_or(0.0, |until| time - until);
        if without > NO_PICTURES {
            (now.channel, now.missed) = (None, true);
            now.choice = Choice::default();
        } else if minimized {
            // the player can do nothing meanwhile
            now.game_at += without;
            self.told_at += without;
            self.screen_at += without;
            self.new_at += without;
        }
        if now.play.looked_at.is_none() && (time - self.new_at > NOTHING_NEW || time - self.screen_at > UNKNOWN_WORLD) {
            now.channel = None; // another channel can have been chosen unseen
            (now.choice.ring, now.choice.rings, now.choice.sure) = (None, 0, false);
        }
        // From the characters it is not far to another world. A black screen does not prove that the game follows, nor that it was there just before.
        if now.missed && (!now.playing || !known || time - now.game_at > NO_PICTURES_WORLD) {
            now.server = None;
        }
        if tells || self.pictures_until.is_none() {
            if self.pictures_until.is_none() || !(seen.again() || minimized) {
                self.new_at = time;
            }
            self.pictures_until = Some(time);
        }
    }
}

impl Choice {
    /// One picture whose sign says "Select a world/channel".
    fn choose(&mut self, time: f64, again: bool, shown: Seen) {
        if shown.scroll == Some(false) && self.world.is_some() {
            if !self.gone {
                self.leave(time); // the sign lags: the characters are there already
            }
            return;
        }
        if self.gone || shown.world.is_none() || shown.world != self.world {
            *self = Self::default(); // also a scroll without a name, and one that cannot be told
            if shown.world.is_none() {
                return;
            }
            self.world = shown.world;
        }
        let new = u32::from(!again); // the last picture sent once more is no second look
        self.worlds = (self.worlds + new).max(1);
        if shown.ring.is_none() || shown.ring != self.ring {
            (self.ring, self.rings, self.sure) = (shown.ring, 0, false);
        }
        if shown.ring.is_some() {
            self.rings = (self.rings + new).max(1);
            self.sure = self.sure || shown.connecting || self.rings >= TWICE;
        }
        // A ring that the box hides in part gets no more time than one without the box, so that a refusal and another choice never fit in.
        self.with_box = shown.connecting && !shown.ring.is_some_and(box_over);
        self.last = time;
    }

    /// The characters came at this time: what of the choice cannot have changed since the last picture of it.
    fn leave(&mut self, time: f64) {
        let waited = time - self.last;
        if waited > WITH_BOX {
            *self = Self::default();
            return;
        }
        self.gone = true;
        let sure = self.sure;
        if waited > if self.with_box { CHANNEL_WITH_BOX } else { WITHOUT_BOX } {
            self.sure = false;
        }
        if !self.sure {
            self.ring = None;
        }
        if !sure && self.worlds < TWICE {
            *self = Self::default();
        }
    }
}

impl Known {
    /// The sign says "Select a character". Whether that made a world known.
    fn arrive(&mut self, time: f64) -> bool {
        if self.at_characters {
            return false;
        }
        if self.server.is_some() {
            self.channel = None; // neither the login nor the channels were seen since it was chosen: a change of character
            return false;
        }
        if self.choice.world.is_some() && !self.choice.gone {
            self.choice.leave(time);
        }
        let Choice { world, ring, last, .. } = self.choice;
        *self = Self { at_characters: true, ..Self::default() };
        if world.is_some() {
            (self.server, self.channel, self.read_at, self.channel_at) = (world.map(Into::into), ring, last, last);
        }
        world.is_some()
    }
}
