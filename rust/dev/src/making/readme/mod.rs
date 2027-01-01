//! `leafpeek-dev readme-pictures`: makes the README's pictures of LeafPeek (docs/screenshots/README.md).
//!
//! A real host reads pictures with LeafPeek's own plugins, and the real web page and the real overlay show what was read. Nothing is captured from a screen,
//! and no window is opened. There are two kinds:
//!
//! - **Pictures of the web page.** Everything in them is invented: the shops, their sellers, the prices, the character. The host reads a game window that is
//!   made here (`drawn`).
//! - **Pictures of the overlay on the real game.** The host reads pictures that the owner stored, and the overlay is drawn on them. The owner allowed this on
//!   2026-12-26 for the README's pictures alone; `scenes` says from which pictures they are made and what is covered in each. The prices that LeafPeek
//!   compares with are invented.
//!
//! **The names.** No name of a real player may ever be readable in a picture: no seller, character, guild, shop title or chat. Invented names say that they are
//! invented (ShopOne, YourName). In a picture of the real game every name and all chat is covered with full black before anything is drawn on it. A blur is not
//! enough, since it can be undone.

mod drawn;
mod market;
mod on_the_game;
mod page;
mod scenes;
mod shown;
#[cfg(test)]
mod tests;

use std::path::{Path, PathBuf};
use std::sync::Arc;

use commands::arguments::Given;
use commands::around::Around;
use picture::Pixels;
use png::{BitDepth, ColorType, Compression, Encoder};

use super::Done;
use super::repository::Repository;
use super::templates::grouped;
use drawn::{Player, Shop};
use page::Page;
use scenes::{SCENES, Scene};
use shown::Shown;

/// Bytes of one picture: the game's drawing holds far more than a web page.
const LARGEST: usize = 300_000;
const LARGEST_OF_THE_GAME: usize = 900_000;
/// Pixels of the picture for one of the page or of the game, along each side.
const FINE: usize = 2;

// What is invented for the web page's pictures.
const PLAYER: Player = Player { name: "YourName", job: "Hunter", hp: "[1200/1500]", mp: "[640/800]", needed: 324_260 };
/// What the character begins with.
const EXP: i64 = 101_400;
/// What happens in the hunt before the shop is opened: the messages of one moment, and the EXP in them. One moment follows the other every 6 seconds.
const HUNT: [(&str, i64); 4] = [("You received EXP (+230)", 230), ("You have gained mesos (+184)", 0), ("Leather x1 earned. (Etc)", 0), ("You received EXP (+230)", 230)];
const MOMENTS: usize = 60;
const SHOP: Shop = Shop {
    title: scenes::TITLE,
    seller: "ShopSeven",
    rows: &[("Mithril Ore", 3_100, 24), ("Drake Skull", 2_290, 60), ("Power Crystal Ore", 26_500, 3), ("Leather", 780, 85), ("Dragon Skin", 8_650, 12), ("Garnet Ore", 3_600, 40)],
};

/// The pictures of the web page. From a width of 1200 on the plugins' cards stand side by side in the overview, and at its height their second row ends.
const PAGES: [(&str, Page); 3] = [
    ("market-analyzer", Page { route: "plugin/market_analyzer", size: (1120, 867), item: "", part: None }),
    ("overview", Page { route: "overview", size: (1200, 812), item: "", part: None }),
    ("item-history", Page { route: "plugin/market_analyzer", size: (1440, 2600), item: "Mithril Ore", part: Some((264, 824, 1412, 1670)) }),
];
/// Made when none is named.
const MADE: [&str; 2] = ["overlay-equipment", "item-history"];
/// In the README too, and never written over: they show the Progression Tracker, the Debugger or Party Quester, which are files for a page or for Node and so not in this program. A picture made now would lack them.
const STAY: [&str; 6] = ["overlay", "overlay-unread", "overlay-tracker", "overlay-settings", "overview", "market-analyzer"];

fn scene(name: &str) -> Option<&'static Scene> {
    SCENES.iter().find(|scene| scene.name == name)
}

pub fn names() -> Vec<&'static str> {
    PAGES.iter().map(|(name, _)| *name).chain(SCENES.iter().map(|scene| scene.name)).collect()
}

pub fn run(given: &Given, around: &Around) -> Done {
    let repository = Repository::new(given)?;
    let to = given.text("to").map_or_else(|| repository.top().join("docs/screenshots"), PathBuf::from);
    let named = given.texts("pictures").filter(|named| !named.is_empty()).unwrap_or_else(|| MADE.to_vec());
    if given.text("to").is_none() {
        may_be_replaced(&named)?;
    }
    let recordings = around.data_folder(false).map_err(|ended| ended.0)?.join("recordings");
    make(&named, &repository, &recordings, &to).map(|()| 0)
}

/// Refuses a picture that would be poorer than the one in the README.
fn may_be_replaced(named: &[&str]) -> Result<(), String> {
    match named.iter().find(|name| STAY.contains(name)) {
        Some(name) => {
            Err(format!("{name} shows plugins that this command cannot start any more, so the README keeps the picture that it has. With --to FOLDER one without them is made"))
        }
        None => Ok(()),
    }
}

fn make(chosen: &[&str], repository: &Repository, recordings: &Path, to: &Path) -> Result<(), String> {
    if let Some(why) = chosen.iter().filter_map(|name| scene(name)).find_map(|scene| scene.missing(recordings)) {
        return Err(why);
    }
    let mut made: Option<(Shown, Folder)> = None; // the one host whose made windows all pictures of the page share. It ends before its folder goes
    for name in chosen {
        let pixels = if let Some(scene) = scene(name) {
            let folder = Folder::new()?;
            on_the_game::picture(scene, &played(&folder.0, scene, recordings)?, recordings)?
        } else {
            let page = PAGES.iter().find(|(own, _)| own == name).map(|(_, page)| page).ok_or_else(|| format!("there is no picture {name}"))?;
            if made.is_none() {
                let folder = Folder::new()?;
                let shown = hunted(&folder.0, repository)?;
                made = Some((shown, folder));
            }
            let Some((shown, folder)) = &mut made else { continue };
            page.picture(shown, repository, &folder.0)?
        };
        println!("{}", save(&to.join(format!("{name}.png")), &pixels, scene(name).is_some())?);
    }
    Ok(())
}

/// A host that has read the made windows: a hunt, and then a shop.
fn hunted(folder: &Path, repository: &Repository) -> Result<Shown, String> {
    let fixture = |name: &str| {
        let file = repository.fixtures().join(name);
        let data = std::fs::read(&file).map_err(|error| files::said(&error, &file))?;
        engine::png_files::decoded(&data).ok_or_else(|| format!("{} cannot be read", file.display()))
    };
    let (bar, coin) = (fixture("status_bar/level-41.png")?, fixture("player-shop-coin.png")?);
    let window = |exp: i64, message: Option<&str>, shop: bool| drawn::window(&bar, &PLAYER, exp, message, shop.then_some((&SHOP, &coin))).map(Arc::new);
    let shown = Shown::new(folder, market::two_weeks)?;
    let (mut exp, first) = (EXP, window(EXP, None, false)?);
    shown.read(&first, 3, 2.0)?;
    for (message, gained) in HUNT.iter().cycle().take(MOMENTS) {
        exp += gained;
        shown.read(&window(exp, Some(message), false)?, 2, 2.0)?;
        shown.read(&window(exp, None, false)?, 1, 2.0)?;
    }
    shown.read(&window(exp, None, true)?, 24, 0.25)?; // for long enough that the page says how many pictures are read each second
    Ok(shown)
}

/// A host that has read the stored pictures of the real game that a scene names, with invented names in them.
fn played(folder: &Path, scene: &Scene, recordings: &Path) -> Result<Shown, String> {
    let shown = Shown::new(folder, market::last_week)?;
    let mut last = None;
    scene.play(recordings, |(pixels, seconds)| {
        let pixels = Arc::new(pixels);
        shown.read(&pixels, 1, seconds)?;
        last = Some(pixels);
        Ok(())
    })?;
    // The last one stands for six seconds, so that all that waits a moment is there, and how many pictures are read each second
    last.map_or(Ok(()), |last| shown.read(&last, 24, 0.25))?;
    Ok(shown)
}

/// The picture alone as a PNG file: it holds no name, path or date.
fn packed(pixels: &Pixels) -> Result<Vec<u8>, String> {
    let side = |length: usize| u32::try_from(length).map_err(|error| error.to_string());
    let mut data = Vec::new();
    let mut encoder = Encoder::new(&mut data, side(pixels.width())?, side(pixels.height())?);
    encoder.set_color(ColorType::Rgb);
    encoder.set_depth(BitDepth::Eight);
    encoder.set_compression(Compression::High);
    let values: Vec<u8> = pixels.view().rows().flatten().flat_map(|&[blue, green, red]| [red, green, blue]).collect();
    let mut writer = encoder.write_header().map_err(|error| error.to_string())?;
    writer.write_image_data(&values).and_then(|()| writer.finish()).map_err(|error| error.to_string())?;
    Ok(data)
}

/// Writes the picture, and gives the line that says so. One that is too large is not written.
fn save(file: &Path, pixels: &Pixels, of_the_game: bool) -> Result<String, String> {
    let (data, most) = (packed(pixels)?, if of_the_game { LARGEST_OF_THE_GAME } else { LARGEST });
    let (name, bytes) = (super::game_frames::name(file), grouped(data.len() as i64));
    if data.len() > most {
        return Err(format!("{name} would have {bytes} bytes, more than {}: show less in it.", grouped(most as i64)));
    }
    let folder = file.parent().unwrap_or(Path::new("."));
    std::fs::create_dir_all(folder).map_err(|error| files::said(&error, folder))?;
    std::fs::write(file, &data).map_err(|error| files::said(&error, file))?;
    Ok(format!("{name}: {} x {}, {bytes} bytes", pixels.width(), pixels.height()))
}

/// A folder for one host, which goes with it.
struct Folder(PathBuf);

impl Folder {
    fn new() -> Result<Self, String> {
        static MADE: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
        let number = MADE.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        let folder = std::env::temp_dir().join(format!("leafpeek-readme-{}-{number}", std::process::id()));
        std::fs::create_dir(&folder).map_err(|error| files::said(&error, &folder))?;
        Ok(Self(folder))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0); // it lies in the folder for such things, so what stays goes one day
    }
}
