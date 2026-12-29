//! Only the panels that somebody needs are read, and nothing else changes by that. Follows the first half of `tests/test_needed.py`; what the engine tells over time
//! with one need after another is in `rust/books/engine_runs.jsonl.gz`, and which plugin needs what in `host-loop.jsonl`.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_engine::inputs::PushInput;
use leafpeek_engine::seen::Around;
use leafpeek_engine::{Engine, GameWindow, Log, Look, Observation, Options, Picture, png_files};
use picture::{LetterSet, Pixels};
use reader::analysis::{ALL, Asked, Found, NOT_NEEDED, Wanted, analyse_wanted};
use system::{Rect, Size};
use types::{ReadArea, Reading};

type Done = Result<(), String>;

const ALWAYS: [&str; 3] = ["status_bar", "minimap", "change_channel"];
const FIVE: [&str; 5] = ["gain_messages", "shop", "player_shop", "inventory", "descriptions"];

fn pixels(name: &str) -> Result<Pixels, String> {
    let data = std::fs::read(Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures").join(name)).map_err(|error| error.to_string())?;
    png_files::decoded(&data).ok_or_else(|| format!("{name} is no picture"))
}

/// Copies this area of one picture to the same place of another.
fn paste(to: &mut Pixels, from: &Pixels, area: &ReadArea) {
    let of = |number: i64| usize::try_from(number).unwrap_or_default();
    let (left, width) = (of(area.x), of(area.width));
    for row in of(area.y)..of(area.y + area.height) {
        to.row_mut(row).iter_mut().zip(from.view().row(row)).skip(left).take(width).for_each(|(to, from)| *to = *from);
    }
}

fn read(pixels: &Pixels, letters: LetterSet, needed: Option<&BTreeSet<&'static str>>) -> Found {
    let asked = Asked { browser: false, letters, kept: None, panels: ALL };
    analyse_wanted(pixels, &asked, Wanted { needed, ..Wanted::default() }, &mut |_| ())
}

#[test]
fn what_is_needed_is_read_as_when_everything_is_and_the_rest_is_only_found() -> Done {
    let needs: [&[&str]; 6] = [&["gain_messages", "shop", "inventory", "descriptions"], &["player_shop", "descriptions"], &[], &["gain_messages"], &["shop", "inventory"], &FIVE];
    let stories = (0..8).map(|number| format!("story-panels-{number:03}-own-mac.png")).chain(["double-072-own-windows.png".to_owned()]);
    let mut left_unread = BTreeSet::new();
    for name in stories {
        let (pixels, letters) = (pixels(&name)?, if name.contains("windows") { LetterSet::Windows } else { LetterSet::Crossover });
        let whole = read(&pixels, letters, None).analysis;
        for need in needs {
            let needed: BTreeSet<&str> = ALWAYS.iter().chain(need).copied().collect();
            let some = read(&pixels, letters, Some(&needed)).analysis;
            assert_eq!((some.scale, some.readings.len()), (whole.scale, whole.readings.len()), "{name}, {need:?}");
            for (its, reader) in ALL.iter().flat_map(|panel| panel.readers().iter().map(move |reader| (*panel, reader))) {
                let (panel, area) = (its.name(), whole.areas.get(reader.name()));
                // One that is only looked for when needed has no area otherwise
                let area = area.filter(|_| needed.contains(panel) || !its.only_when_needed());
                let left_out = area.is_some() && !needed.contains(panel);
                let expected = area.map(|area| if left_out { ReadArea { reason: NOT_NEEDED, ..area.clone() } } else { area.clone() });
                assert_eq!(some.areas.get(reader.name()), expected.as_ref(), "{name}, {need:?}");
                for value in reader.produces() {
                    // One that is not even looked for says so whether it is open or not
                    let unasked = left_out || its.only_when_needed() && !needed.contains(panel);
                    let expected = if unasked { Some(Reading::none(NOT_NEEDED)) } else { whole.readings.get(value).cloned() };
                    assert_eq!(some.readings.get(value), expected.as_ref(), "{name}, {need:?}: {value}");
                }
                if left_out {
                    left_unread.insert(panel);
                }
            }
            let of = |reader: &str| ALL.iter().find(|panel| panel.readers().iter().any(|one| one.name() == reader)).map(|panel| panel.name());
            let expected: Vec<_> = whole.unread.iter().filter(|part| of(part.reader).is_some_and(|panel| needed.contains(panel))).collect();
            assert_eq!(some.unread.iter().collect::<Vec<_>>(), expected, "{name}, {need:?}");
        }
    }
    assert_eq!(left_unread, BTreeSet::from(FIVE), "each was open somewhere");
    Ok(())
}

/// An engine that is shown pictures by hand, and the files that it writes.
struct Shown {
    engine: Engine,
    files: Arc<Memory>,
    time: f64,
}

impl Shown {
    fn new(options: impl FnOnce(Options<'static>) -> Options<'static>) -> Result<Self, String> {
        let files = Arc::new(Memory::new(|| 0.0));
        let read = files.clone();
        let around = Around { files: files.clone(), read: Arc::new(move |path| read.read(path)), now: Arc::new(String::new), log: Log::to(|_, _| ()) };
        let input = Arc::new(PushInput::new(Arc::new(|| 0.0), 2, None));
        Ok(Self { engine: Engine::new(input, options(Options::new(around)))?, files, time: 0.0 })
    }

    fn show(&mut self, pixels: &Arc<Pixels>, times: usize) {
        for _ in 0..times {
            self.time += 0.5;
            let drawing = Size { width: pixels.width() as u32, height: pixels.height() as u32 };
            let screen = Rect { x: 0.0, y: 0.0, width: drawing.width.into(), height: drawing.height.into() };
            let window = GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None };
            let look = Look::Picture(Picture { window, pixels: pixels.clone(), again: false, parts: None, surface: None });
            self.engine.take(|| Ok(Some(Observation { time: self.time, look })));
        }
    }

    fn pictures(&self, folder: &str) -> usize {
        self.files.walk(Path::new(folder)).iter().filter(|file| file.path.ends_with(".png")).count()
    }
}

/// A picture of a shop with a description over it whose name and numbers cannot be read: both kinds of samples come from the description.
#[test]
fn no_sample_of_letters_is_taken_from_a_description_that_nobody_needs() -> Done {
    let picture = Arc::new(pixels("story-samples-000-own-windows.png")?);
    for (more, kept) in [(None, 0), (Some("descriptions"), 1)] {
        let mut shown = Shown::new(|options| Options { font_set: "windows".to_owned(), keep_samples: Some(PathBuf::from("/samples")), ..options })?;
        shown.engine.need(Some(ALWAYS.into_iter().chain(["shop"]).chain(more)));
        shown.show(&picture, 2);
        let there = shown.engine.state().now().looked.area("descriptions").is_some();
        shown.engine.stop();
        assert!(there, "the description is open");
        assert_eq!(shown.pictures("/samples/bold14"), kept, "needed: {more:?}");
    }
    Ok(())
}

/// The description covers a part of what is behind it, which nobody tells the learner who reads no descriptions.
#[test]
fn an_item_is_learned_only_while_no_description_is_open_also_when_nobody_needs_descriptions() -> Done {
    let (inventory, described) = (pixels("story-panels-008-own-mac.png")?, pixels("story-panels-005-own-mac.png")?);
    let place = |pixels: &Pixels, name: &str| read(pixels, LetterSet::Crossover, None).analysis.areas.get(name).cloned().ok_or(format!("no {name}"));
    let mut both = inventory.clone();
    paste(&mut both, &described, &place(&described, "descriptions")?);
    assert_eq!(place(&both, "inventory")?, place(&inventory, "inventory")?);
    for (picture, open) in [(inventory, false), (both, true)] {
        let mut shown = Shown::new(|options| Options { learn: Some(PathBuf::from("/learned")), ..options })?;
        shown.engine.need(Some(ALWAYS.into_iter().chain(["inventory"])));
        shown.show(&Arc::new(picture), 3);
        let looked = shown.engine.state().now().looked;
        shown.engine.stop();
        assert_eq!(looked.area("descriptions").map(|area| area.reason), open.then_some(NOT_NEEDED));
        assert_eq!(shown.pictures("/learned") > 0, !open, "a description is open: {open}");
    }
    Ok(())
}
