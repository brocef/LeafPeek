//! The README's pictures of the overlay on the real game (docs/screenshots/README.md): from which stored pictures they are made, and what is covered in each.
//!
//! **The exception.** Whole pictures of the game never enter the repository, since they show other players' names and chat (docs/design.md, section 14.5). On
//! 2026-12-26 the owner allowed one exception, for the finished pictures of the README alone: they may show the real game under the overlay, with every name
//! and all chat covered.
//!
//! **How a picture is made.** A real host reads pictures of the game that the owner stored in the data folder. Before it reads them, the names that LeafPeek
//! itself would show (the seller's and the player's own) are replaced by invented ones. The prices of the market before that are invented too. Then the last
//! picture is covered, and only then is the real overlay drawn on it, at its true place.
//!
//! **Names.** Every box in `cover` is filled with black, not blurred: a blur can be undone. The boxes are listed by hand for each picture, from a look at the
//! whole picture, since a search could miss one. They cover the names under figures and over shops, guilds, chat balloons, shop titles, the chat window and its
//! input line, the player's own name, and lists of players. What stands outside `part` is cut off and never saved. Who changes a scene looks at the finished
//! picture at full size, and has somebody else look too.
//!
//! The stored pictures are only read, and never copied. Without them this says so and stops.

use std::path::{Path, PathBuf};

use picture::Pixels;

use super::drawn::{self, SIZE};

/// Left, top, right and bottom, in the game's pixels; the last two are the first that are not in it.
pub type Box = (usize, usize, usize, usize);

/// What the host reads in the place of the real names.
const OWNER: &str = "YourName";
const SELLER: &str = "ShopSeven";
pub const TITLE: &str = "Made-up wares";
/// Where the open shop's window begins in these pictures, its row and its column.
const SHOP_AT: (usize, usize) = (152, 422);
/// What the status bar shows in the hunt's picture, and what level 41 needs.
const HUNT_EXP: i64 = 283_428;
const HUNT_NEEDS: i64 = 324_251;
/// An invented hunt that ends at that picture: the message of one moment, and the EXP in it. One moment follows the other every 6 seconds.
const HUNT: [(&str, i64); 8] = [
    ("You received EXP (+92)", 92),
    ("You have gained mesos (+87)", 0),
    ("You received EXP (+92)", 92),
    ("Leather x1 earned. (Etc)", 0),
    ("You received EXP (+138)", 138),
    ("Firewood x1 earned. (Etc)", 0),
    ("You received EXP (+92)", 92),
    ("You have gained mesos (+112)", 0),
];
const MOMENTS: usize = 140;

pub const MARKET: &str = "market_analyzer";
pub const TRACKER: &str = "progression_tracker";

pub struct Scene {
    pub name: &'static str,
    /// Its folder in the data folder's `recordings`.
    pub recording: &'static str,
    /// The first and the last picture that the host reads, a quarter of a second apart. The last one is the picture shown.
    pub reads: (u32, u32),
    /// In the picture shown.
    pub cover: &'static [Box],
    /// What the README's picture keeps of it.
    pub part: Box,
    /// Whether a player's shop is open, whose seller gets an invented name.
    pub shop: bool,
    /// Whether the invented hunt comes before the picture shown.
    pub hunt: bool,
    /// The plugin at which the overlay's settings window is open.
    pub settings: Option<&'static str>,
    /// Plugins that the player does not show on the game.
    pub hidden: &'static [&'static str],
    /// Where the player dragged a plugin's card.
    pub placed: &'static [(&'static str, (f64, f64))],
}

const NOTHING: Scene = Scene { name: "", recording: "", reads: (1, 1), cover: &[], part: (0, 0, 0, 0), shop: false, hunt: false, settings: None, hidden: &[], placed: &[] };

/// An open shop's title, its seller and the player's own name are the boxes (436, 158, 932, 177), (435, 286, 520, 301) and (663, 286, 749, 301).
#[rustfmt::skip]
pub const SCENES: [Scene; 5] = [
    // A shop that sells for more and for less than the market.
    Scene {
        name: "overlay", recording: "capture-20261208-123008", part: (0, 0, 950, 570), shop: true,
        cover: &[
            (206, 2, 312, 34), (361, 0, 467, 27), (493, 0, 600, 27), (626, 0, 735, 27), (776, 3, 881, 34), (901, 0, 950, 27), // shops' names and balloons, from the left
            (226, 129, 300, 147), (372, 129, 444, 147), (505, 129, 588, 147), (653, 129, 709, 147), (808, 129, 852, 147), (934, 129, 950, 147), // the names under those
            (160, 210, 268, 244), (300, 210, 409, 244), (196, 339, 235, 356), (317, 339, 392, 356),
            (136, 443, 242, 478), (262, 451, 369, 483), (391, 443, 422, 478),
            (436, 158, 932, 177), (435, 286, 520, 301), (663, 286, 749, 301), (660, 313, 806, 332),
        ],
        ..NOTHING
    },
    // The mouse on a scrolled cape.
    Scene {
        name: "overlay-equipment", recording: "four-page-shop-2026-12-25", reads: (230, 262), part: (423, 304, 964, 694), shop: true,
        cover: &[(660, 313, 822, 358), (648, 580, 748, 601), (654, 602, 710, 620), (801, 579, 846, 597)],
        ..NOTHING
    },
    // The pointer on the name in an item's description, which stands there with its maker's name above it.
    Scene {
        name: "overlay-unread", recording: "four-page-shop-2026-12-25", reads: (230, 268), part: (0, 0, 950, 570), shop: true,
        cover: &[
            (192, 0, 300, 27), (330, 0, 438, 27), (478, 2, 587, 34), (622, 0, 729, 27), (746, 0, 853, 27), (874, 0, 950, 27),
            (219, 129, 273, 147), (357, 129, 414, 147), (505, 129, 563, 147), (632, 129, 718, 147), (783, 129, 815, 147), (912, 128, 947, 148),
            (200, 147, 276, 166), (505, 148, 950, 152), (148, 203, 257, 238), (271, 203, 380, 238), (390, 210, 422, 241),
            (182, 339, 224, 356), (154, 356, 235, 377), (300, 339, 352, 356), (408, 350, 422, 374),
            (131, 452, 237, 483), (251, 444, 360, 480), (377, 444, 422, 480),
            (436, 158, 932, 177), (435, 286, 520, 301), (663, 286, 749, 301), (660, 313, 822, 358), (696, 524, 786, 543),
        ],
        ..NOTHING
    },
    // A hunt, with the Tracker's card dragged below the minimap.
    Scene {
        name: "overlay-tracker", recording: "gains-bright", reads: (259, 259), part: (0, 0, 1010, 612), hunt: true, hidden: &[MARKET], placed: &[(TRACKER, (8.0, 200.0))],
        cover: &[(664, 579, 750, 598)],
        ..NOTHING
    },
    // The overlay's own settings.
    Scene {
        name: "overlay-settings", recording: "auto-new-level-digit-20261211-113610", part: (0, 0, 940, 600), settings: Some(MARKET),
        placed: &[(MARKET, (505.0, 44.0)), (TRACKER, (505.0, 110.0))],
        cover: &[(846, 546, 918, 566)],
        ..NOTHING
    },
];

/// A picture of the real game in which every box is black. Only `Scene::covered` makes one, so that nothing else can be given out.
#[derive(Debug)]
pub struct Covered(Pixels);

impl Covered {
    pub fn pixels(&self) -> &Pixels {
        &self.0
    }
}

/// How many pixels in these boxes are not full black. A box that reaches out of the picture is an error: it was meant for a picture of another size.
pub fn left_uncovered(pixels: &Pixels, cover: &[Box]) -> Result<usize, String> {
    let mut found = 0;
    for &(left, top, right, bottom) in cover {
        if left >= right || top >= bottom || right > pixels.width() || bottom > pixels.height() {
            return Err(format!("the box from ({left}, {top}) to ({right}, {bottom}) does not lie in the picture, so nobody knows what it covers"));
        }
        let rows = pixels.view().rows().skip(top).take(bottom - top);
        found += rows.flat_map(|row| row.iter().take(right).skip(left)).filter(|pixel| **pixel != [0; 3]).count();
    }
    Ok(found)
}

/// Makes every box black, and looks whether nothing was left in one.
pub fn covered(mut pixels: Pixels, cover: &[Box]) -> Result<Covered, String> {
    if cover.is_empty() {
        return Err("no box is listed for this picture of the game, and every one shows names".to_owned());
    }
    if (pixels.width(), pixels.height()) != SIZE {
        return Err(format!("the stored picture is {} x {}, and the boxes are for {} x {}", pixels.width(), pixels.height(), SIZE.0, SIZE.1));
    }
    for &(left, top, right, bottom) in cover {
        (top..bottom).for_each(|row| pixels.row_mut(row).iter_mut().take(right).skip(left).for_each(|pixel| *pixel = [0; 3]));
    }
    match left_uncovered(&pixels, cover)? {
        0 => Ok(Covered(pixels)),
        left => Err(format!("{left} pixels in the boxes are not black")),
    }
}

/// A picture for the host, and the seconds since the one before.
pub type Read = (Pixels, f64);

impl Scene {
    fn file(&self, recordings: &Path, number: u32) -> PathBuf {
        recordings.join(self.recording).join("frames").join(format!("{number:06}.png"))
    }

    /// Why this scene cannot be made on this computer.
    pub fn missing(&self, recordings: &Path) -> Option<String> {
        let gone = [self.reads.0, self.reads.1].map(|number| self.file(recordings, number)).into_iter().find(|file| !file.is_file())?;
        Some(format!(
            "The stored picture {} is not on this computer. The README's pictures of the game can be made only where the owner's recordings are; they never enter \
             the repository.",
            gone.display()
        ))
    }

    fn picture(&self, recordings: &Path, number: u32) -> Result<Pixels, String> {
        let file = self.file(recordings, number);
        let data = std::fs::read(&file).map_err(|error| files::said(&error, &file))?;
        engine::png_files::decoded(&data).ok_or_else(|| format!("{} cannot be read.", file.display()))
    }

    /// Hands on what the host reads: each picture with the invented names in it, or the invented hunt.
    pub fn play(&self, recordings: &Path, mut read: impl FnMut(Read) -> Result<(), String>) -> Result<(), String> {
        for number in self.reads.0..=self.reads.1 {
            let mut pixels = self.picture(recordings, number)?;
            drawn::rename(&mut pixels, OWNER, self.shop.then_some((SHOP_AT, TITLE, SELLER)))?;
            if self.hunt {
                return hunt(&pixels, read);
            }
            read((pixels, 0.25))?;
        }
        Ok(())
    }

    /// The picture shown, with every box black. It is never given out without them.
    pub fn covered(&self, recordings: &Path) -> Result<Covered, String> {
        covered(self.picture(recordings, self.reads.1)?, self.cover)
    }
}

/// The invented hunt: the picture shown, with other EXP on its status bar and one message at a time.
fn hunt(kept: &Pixels, mut read: impl FnMut(Read) -> Result<(), String>) -> Result<(), String> {
    let moments = || HUNT.iter().cycle().take(MOMENTS);
    let mut exp = HUNT_EXP - moments().map(|(_, gained)| gained).sum::<i64>();
    read((drawn::at_exp(kept, exp, HUNT_NEEDS, None)?, 2.0))?;
    for (message, gained) in moments() {
        exp += gained;
        for message in [Some(*message), Some(*message), None] {
            read((drawn::at_exp(kept, exp, HUNT_NEEDS, message)?, 2.0))?;
        }
    }
    Ok(())
}
