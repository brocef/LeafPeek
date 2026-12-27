//! The game's window "Change Channel": the world and the channel the character is on. Follows `leafpeek/builtin/change_channel.py`.
//!
//! The window has a button for each of the 40 channels. The current one is blue until the player clicks another. Then that one is blue, and the current one
//! dark. Only the current channel is read, never which one was clicked. Any button that something covers may be the dark one, so while none is dark each of
//! the others must be seen to be plain. A lighter one, under the mouse, may be the dark one too: nobody has seen how the game draws that. A world whose name
//! is not known gives nothing.

use std::sync::LazyLock;

use picture::{Area, Finder, Pixels, ROUGH, View, colours::within, count};
use types::{ChannelWindow, Reading, Value};

use crate::before_play::{Place, area_at};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::tables::templates;

/// The panel's name, and its reader's.
pub const NAME: &str = "change_channel";
/// The name of the value.
pub const VALUE: &str = "channel_window";

/// Rows and columns of the title in the file; the world's name stands below it.
const TITLE: (usize, usize) = (14, 88);
// Everything below is counted from the title's corner:
/// The world's name with the bare bar after it: x, y, width and height.
const NAME_PLACE: Place = (35, 24, 62, 18);
/// Where the name itself ends.
const NAME_ENDS: usize = 46;
const WORLD: &str = "Windia";
const CHANNELS: usize = 40;
const IN_A_ROW: usize = 8;
/// The first channel's button, how far the next ones stand across and down, and their size.
const FIRST: (usize, usize) = (2, 59);
const STEP: (usize, usize) = (70, 22);
const BUTTON: (usize, usize) = (68, 20);
/// The blue button, the dark one, and any other. The one under the mouse is lighter.
const CURRENT: [u8; 3] = [221, 170, 54];
const OTHER: [u8; 3] = [106; 3];
const PLAIN: [u8; 3] = [177; 3];
/// The share of a button's pixels in its own colour. The letters and the edge take the rest, and the pointer's hand some more. More than `MOST` is a cover
/// of that colour, since it has no letters.
const LEAST: f64 = 0.4;
const MOST: f64 = 0.85;
/// In a browser's pictures: how far the title, the name and the bare bar may be from the game's (mean squared), and how far a button's blue and grey.
const NEAR_TITLE: f64 = 400.0;
const NEAR_NAME: f64 = 200.0;
const NEAR_BAR: f64 = 30.0;
const NEAR_BLUE: u8 = 16;
const NEAR_GREY: u8 = 8;
/// In a browser's pictures the title is looked for only where every 16th column has the window's two bars: the colours in the title's last row and beside
/// the world's name, and how far each may be off. That takes a fraction of the search.
const APART: usize = 16;
const UNDER_TITLE: ([u8; 3], u8) = ([190, 168, 145], 32);
const BESIDE_NAME: ([u8; 3], u8) = ([188, 131, 74], 14);

/// The window's title, with the world's name below it.
static FILE: LazyLock<Pixels> = LazyLock::new(|| templates::CHANGE_CHANNEL.colours());
static TITLE_FINDER: LazyLock<Option<Finder>> = LazyLock::new(|| Finder::new(FILE.view().cut(Area { top: 0, left: 0, height: TITLE.0, width: TITLE.1 }).copied(), None));

/// False when the window cannot be in a browser's picture. Of the title's 88 columns at least five are looked at, and of the 16 beside the name one: below
/// the fourth of them or in the next. Follows `_bars_in_sight`.
fn bars_in_sight(pixels: View) -> bool {
    let columns = Pixels::by_rows(pixels.height(), pixels.width().div_ceil(APART), |row, into| {
        into.iter_mut().zip(pixels.row(row).iter().step_by(APART)).for_each(|(into, pixel)| *into = *pixel);
    });
    let (title, name) = (within(columns.view(), UNDER_TITLE.0, UNDER_TITLE.1), within(columns.view(), BESIDE_NAME.0, BESIDE_NAME.1));
    let down = NAME_PLACE.1 + NAME_PLACE.3 / 2 - (TITLE.0 - 1);
    title.view().rows().zip(name.view().rows().skip(down)).any(|(title, name)| {
        let five = |(title, name): (&[[u8; 1]], &[[u8; 1]])| title.iter().take(4).all(|[yes]| *yes != 0) && name.iter().skip(3).any(|[yes]| *yes != 0);
        title.windows(5).zip(name.windows(5)).any(five)
    })
}

pub struct ChannelPanel;

impl Panel for ChannelPanel {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let title = TITLE_FINDER.as_ref().ok_or(Fault("the window's title is of no use"))?;
        let found = match context.browser {
            true if !bars_in_sight(context.whole) => Vec::new(),
            true => title.places_or_near(context.whole, NEAR_TITLE, ROUGH),
            false => title.places(context.whole),
        };
        match found[..] {
            [place] => Ok(PanelPlace { x: place.left as i64, y: place.top as i64 }),
            _ => Err(NotFound::because("not_open")),
        }
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&ChannelReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition { announced: false, ..ValueDefinition::new("channel_window") }] }
    }
}

/// Whether the name is Windia's, with nothing after it, as "WINDIA 2" would have. Follows `_known_world`.
fn known_world(area: View, browser: bool) -> bool {
    let (_, _, width, height) = NAME_PLACE;
    let there = area.cut(area_at(NAME_PLACE, (0, 0)));
    let own = FILE.view().cut(Area { top: TITLE.0, left: 0, height, width });
    // The sum of squared differences over the name, and over the bar after it
    let (mut name, mut bar) = (0_u32, 0_u32);
    for (there, own) in there.rows().zip(own.rows()) {
        for (column, (there, own)) in there.iter().zip(own).enumerate() {
            let off: u32 = there.iter().zip(own).map(|(one, other)| u32::from(one.abs_diff(*other)).pow(2)).sum();
            *(if column < NAME_ENDS { &mut name } else { &mut bar }) += off;
        }
    }
    if !browser {
        return name + bar == 0;
    }
    let mean = |sum: u32, columns: usize| f64::from(sum) / (3 * height * columns) as f64;
    mean(name, NAME_ENDS) <= NEAR_NAME && mean(bar, width - NAME_ENDS) <= NEAR_BAR
}

/// Whether a button has this colour. Follows `_has`.
fn has(button: View, colour: [u8; 3], near: u8, browser: bool) -> bool {
    let share = count(within(button, colour, if browser { near } else { 0 }).view()) as f64 / (button.height() * button.width()) as f64;
    (LEAST..=MOST).contains(&share)
}

/// `channel_window`: the world and the current channel, while the window shows both. The engine alone goes by it, and offers `server` and `channel`.
struct ChannelReader;

impl Reader for ChannelReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        let (width, height) = (FIRST.0 + STEP.0 * (IN_A_ROW - 1) + BUTTON.0, FIRST.1 + STEP.1 * (CHANNELS / IN_A_ROW - 1) + BUTTON.1);
        AreaSpec { x: 0, y: 0, width: width as i64, height: height as i64, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[VALUE]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        if !known_world(area, context.browser) {
            return Ok(vec![Reading::none("unknown_world")]);
        }
        let (mut current, mut others, mut plain) = (Vec::new(), Vec::new(), 0);
        for number in 0..CHANNELS {
            let (x, y) = (FIRST.0 + STEP.0 * (number % IN_A_ROW), FIRST.1 + STEP.1 * (number / IN_A_ROW));
            let button = area.cut(Area { top: y, left: x, height: BUTTON.1, width: BUTTON.0 });
            if has(button, PLAIN, NEAR_GREY, context.browser) {
                plain += 1;
            } else if has(button, CURRENT, NEAR_BLUE, context.browser) {
                current.push(number + 1);
            } else if has(button, OTHER, NEAR_GREY, context.browser) {
                others.push(number + 1);
            }
        }
        let channel = match (&others[..], &current[..]) {
            ([dark], _) => *dark,
            ([], [blue]) if plain == CHANNELS - 1 => *blue,
            _ => return Ok(vec![Reading::none("covered")]),
        };
        Ok(vec![Reading::of(Value::ChannelWindow(ChannelWindow { server: WORLD, channel: channel as i64 }))])
    }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "change_channel:TITLE" => TITLE,
    "change_channel:NAME" => NAME_PLACE,
    "change_channel:NAME_ENDS" => NAME_ENDS,
    "change_channel:WORLD" => WORLD,
    "change_channel:CHANNELS" => CHANNELS,
    "change_channel:IN_A_ROW" => IN_A_ROW,
    "change_channel:FIRST" => FIRST,
    "change_channel:STEP" => STEP,
    "change_channel:BUTTON" => BUTTON,
    "change_channel:CURRENT" => CURRENT,
    "change_channel:OTHER" => OTHER,
    "change_channel:PLAIN" => PLAIN,
    "change_channel:LEAST" => LEAST,
    "change_channel:MOST" => MOST,
    "change_channel:NEAR_TITLE" => NEAR_TITLE,
    "change_channel:NEAR_NAME" => NEAR_NAME,
    "change_channel:NEAR_BAR" => NEAR_BAR,
    "change_channel:NEAR_BLUE" => NEAR_BLUE,
    "change_channel:NEAR_GREY" => NEAR_GREY,
    "change_channel:APART" => APART,
    "change_channel:UNDER_TITLE" => UNDER_TITLE,
    "change_channel:BESIDE_NAME" => BESIDE_NAME,
}
