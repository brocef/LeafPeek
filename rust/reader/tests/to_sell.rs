//! The game's window "To sell": in windows put together from the template, and in the owner's recordings where this computer has them.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing, clippy::single_range_in_vec_init)]

use std::collections::BTreeSet;
use std::fs::File;
use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Instant;

use leafpeek_reader::analysis::{Asked, Wanted, analyse_in_steps, analyse_wanted};
use leafpeek_reader::panels::{Context, NotFound, Panel, PanelPlace, Reader};
use leafpeek_reader::scale::decided_start;
use leafpeek_reader::status_bar::StatusBar;
use leafpeek_reader::tables::templates::{PLAYER_SHOP, PLAYER_SHOP_BUY_ITEM, PLAYER_SHOP_SELLER_INFO, TO_SELL};
use leafpeek_reader::to_sell::ToSellWindow;
use picture::sent::WAYS;
use picture::{Area, Finder, LetterSet, Pixels, ROUGH, View};
use types::{Analysis, ToSell, Value};

mod from_a_browser;

static ONLY: &[&dyn Panel] = &[&ToSellWindow];
/// The status bar tells the size of the interface in a picture of the game.
static WITH_THE_BAR: &[&dyn Panel] = &[&StatusBar, &ToSellWindow];
/// The pieces of the file: the row where each begins, its height and width, and its row and column in the window.
const TITLE: [usize; 5] = [0, 13, 42, 7, 7];
const BESIDE_THE_BOX: [usize; 5] = [13, 14, 72, 93, 25];
const ITEMS: [[usize; 5]; 2] = [[27, 13, 82, 33, 10], [40, 13, 64, 53, 10]];
const BUNDLES: [[usize; 5]; 2] = [[53, 13, 82, 33, 10], [66, 13, 64, 53, 10]];

fn read(pixels: &Pixels, browser: bool) -> Analysis {
    read_with(pixels, browser, ONLY)
}

fn read_with(pixels: &Pixels, browser: bool, panels: &[&dyn Panel]) -> Analysis {
    analyse_in_steps(pixels, &Asked { browser, letters: LetterSet::Crossover, kept: None, panels }, &mut |_| ())
}

/// The window's corner and its value, or the reason why there is none.
fn found(pixels: &Pixels) -> Result<((i64, i64), ToSell), &'static str> {
    told(&read(pixels, false))
}

fn told(analysis: &Analysis) -> Result<((i64, i64), ToSell), &'static str> {
    let reading = &analysis.readings["to_sell"];
    let Some(Value::ToSell(value)) = &reading.value else { return Err(reading.reason) };
    let area = &analysis.areas["to_sell"];
    Ok(((area.x, area.y), value.clone()))
}

fn laid(pixels: &Pixels, laid: View, top: i64, left: i64) -> Pixels {
    Pixels::by_rows(pixels.height(), pixels.width(), |row, values| {
        for (column, (value, own)) in values.iter_mut().zip(pixels.view().row(row)).enumerate() {
            let at = |place: usize, start: i64| usize::try_from(place as i64 - start).ok();
            *value = at(row, top).zip(at(column, left)).and_then(|(row, column)| laid.pixel(row, column)).unwrap_or(*own);
        }
    })
}

/// The picture with a window at this corner that shows these pieces.
fn window(on: &Pixels, (x, y): (i64, i64), pieces: &[[usize; 5]]) -> Pixels {
    let file = TO_SELL.colours();
    pieces.iter().fold(on.clone(), |on, [from, height, width, top, left]| {
        let piece = file.view().cut(Area { top: *from, left: 0, height: *height, width: *width });
        laid(&on, piece, y + *top as i64, x + *left as i64)
    })
}

fn plain(height: usize, width: usize) -> Pixels {
    Pixels::by_rows(height, width, |_, values| values.fill([90; 3]))
}

fn whole(lines: [[usize; 5]; 2]) -> Vec<[usize; 5]> {
    [vec![TITLE, BESIDE_THE_BOX], lines.to_vec()].concat()
}

const AT: (i64, i64) = (300, 200);

fn value(bundle: Option<bool>, room: (i64, i64)) -> ToSell {
    ToSell { bundle, room }
}

#[test]
fn it_is_found_and_its_words_tell_the_box() {
    let ground = plain(600, 800);
    let room = (800 - 300 - 232, 600 - 200 - 142);
    assert_eq!(found(&ground), Err("not_open"));
    assert_eq!(found(&window(&ground, AT, &whole(ITEMS))), Ok((AT, value(Some(false), room))));
    assert_eq!(found(&window(&ground, AT, &whole(BUNDLES))), Ok((AT, value(Some(true), room))));
    // One of the two lines is enough, and with both covered nothing is said
    for (line, bundle) in [(ITEMS[0], false), (ITEMS[1], false), (BUNDLES[0], true), (BUNDLES[1], true)] {
        assert_eq!(found(&window(&ground, AT, &[TITLE, line])), Ok((AT, value(Some(bundle), room))));
    }
    assert_eq!(found(&window(&ground, AT, &[TITLE])), Ok((AT, value(None, room))));
}

#[test]
fn a_covered_title_changes_nothing() {
    let (shown, hand) = (window(&plain(600, 800), AT, &whole(ITEMS)), plain(32, 32));
    let covered = laid(&shown, hand.view(), AT.1 - 10, AT.0 + 20);
    assert_eq!(found(&covered), found(&shown));
    assert_eq!(found(&laid(&covered, hand.view(), AT.1 + 90, AT.0 + 40)), Err("not_open"));
}

#[test]
fn two_such_windows_are_none() {
    let one = window(&plain(600, 800), AT, &whole(ITEMS));
    assert_eq!(found(&window(&one, (20, 20), &whole(ITEMS))), Err("not_open"));
    // Nor when only the words beside the box are there twice
    let words = window(&plain(600, 800), AT, &[BESIDE_THE_BOX]);
    assert_eq!(found(&window(&words, (20, 20), &[BESIDE_THE_BOX])), Err("not_open"));
}

#[test]
fn at_the_edges() {
    let ground = plain(600, 800);
    assert_eq!(found(&window(&ground, (568, 529), &whole(ITEMS))), Ok(((568, 529), value(Some(false), (0, 0)))));
    let outside = window(&ground, (-4, 200), &whole(ITEMS)); // the title begins 3 pixels from the edge
    assert_eq!(found(&outside), Err("off_screen"));
    assert!(read(&outside, false).areas.contains_key("to_sell"), "it still counts as open");
    assert!(!read(&ground, false).areas.contains_key("to_sell"));
}

/// As the game draws it at 2560 x 1440: the area is told in the picture's own pixels, and the room in those of the interface.
#[test]
fn at_double_size() {
    let shown = window(&plain(720, 1280), AT, &whole(BUNDLES));
    let doubled = Pixels::by_rows(1440, 2560, |row, values| {
        values.iter_mut().zip(shown.view().row(row / 2).iter().flat_map(|pixel| [pixel; 2])).for_each(|(value, pixel)| *value = *pixel);
    });
    let analysis = read(&doubled, false);
    let area = &analysis.areas["to_sell"];
    assert_eq!((area.x, area.y, area.width, area.height, area.scale), (2 * AT.0, 2 * AT.1, 464, 284, 2));
    assert_eq!(told(&analysis).unwrap().1, value(Some(true), (1280 - 300 - 232, 720 - 200 - 142)));
}

/// Colours that change from place to place, as the game's pictures have.
fn coloured(height: usize, width: usize) -> Pixels {
    Pixels::by_rows(height, width, |row, values| {
        values.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [(row * 7 % 256) as u8, (column * 5 % 256) as u8, ((row + column) * 3 % 256) as u8]);
    })
}

/// `window` with the ground of each piece going on for 3 pixels round it, as in the game: a browser lets the colours beside a word run into it.
fn on_its_ground(on: &Pixels, (x, y): (i64, i64), pieces: &[[usize; 5]]) -> Pixels {
    let file = TO_SELL.colours();
    let wider = pieces.iter().fold(on.clone(), |on, [from, height, width, top, left]| {
        let inside = |place: usize, size: usize| place.saturating_sub(3).min(size - 1);
        let piece = Pixels::by_rows(height + 6, width + 6, |row, values| {
            values.iter_mut().enumerate().for_each(|(column, value)| *value = file.view().pixel(from + inside(row, *height), inside(column, *width)).unwrap());
        });
        laid(&on, piece.view(), y + *top as i64 - 3, x + *left as i64 - 3)
    });
    window(&wider, (x, y), pieces)
}

#[test]
fn it_is_read_from_a_browser_in_each_way_of_sending() {
    let ground = coloured(600, 800);
    let room = (800 - 300 - 232, 600 - 200 - 142);
    let (all, hand) = (|lines| on_its_ground(&ground, AT, &whole(lines)), plain(32, 32));
    let title_covered = laid(&all(ITEMS), hand.view(), AT.1 - 10, AT.0 + 20);
    for way in WAYS {
        let found = |drawn: &Pixels| from_a_browser::read(drawn, &ToSellWindow, Some(way));
        let is = |bundle| Ok((AT, Value::ToSell(value(bundle, room))));
        assert_eq!(found(&ground), Err("not_open"), "{way:?}");
        assert_eq!((found(&all(ITEMS)), found(&all(BUNDLES))), (is(Some(false)), is(Some(true))), "{way:?}");
        assert_eq!(found(&title_covered), is(Some(false)), "{way:?}: the title is covered");
        for (line, bundle) in [(ITEMS[0], false), (ITEMS[1], false), (BUNDLES[0], true), (BUNDLES[1], true)] {
            assert_eq!(found(&on_its_ground(&ground, AT, &[TITLE, line])), is(Some(bundle)), "{way:?}: {line:?}");
        }
        assert_eq!(found(&on_its_ground(&ground, AT, &[TITLE])), is(None), "{way:?}: no line");
        for line in [ITEMS[0], BUNDLES[1]] {
            let one = on_its_ground(&ground, AT, &[TITLE, line]);
            let under = laid(&one, plain(4, 8).view(), AT.1 + line[3] as i64 + 2, AT.0 + line[4] as i64 + 20);
            assert_eq!(found(&under), is(None), "{way:?}: something lies over a part of {line:?}");
        }
        for pieces in [whole(ITEMS), vec![BESIDE_THE_BOX]] {
            let one = on_its_ground(&ground, AT, &pieces);
            assert_eq!(found(&on_its_ground(&one, (20, 20), &pieces)), Err("not_open"), "{way:?}: two are not this window");
        }
    }
}

/// Nothing can be sold in another player's shop, so there the search is spared. A browser's picture at normal size has no shop and no inventory that read.
#[test]
fn from_a_browser_it_is_not_looked_for_beside_another_player_s_shop_or_at_normal_size() {
    let shown = on_its_ground(&laid(&coloured(600, 800), PLAYER_SHOP.colours().view(), 30 + 132, 20 + 110), (560, 300), &whole(ITEMS));
    let button = |look: &Pixels, (left, top): (i64, i64)| laid(&shown, look.view(), 30 + top, 20 + left);
    let (buy, info) = (button(&PLAYER_SHOP_BUY_ITEM.colours(), (144, 93)), button(&PLAYER_SHOP_SELLER_INFO.colours(), (142, 60)));
    let found = |drawn: &Pixels, way| from_a_browser::read(drawn, &ToSellWindow, way).map(|(at, _)| at);
    for way in WAYS.into_iter().filter(|(_, start)| *start == (0, 0)).map(Some) {
        assert_eq!((found(&shown, way), found(&buy, way), found(&info, way)), (Ok((560, 300)), Err("not_open"), Err("not_open")), "{way:?}");
    }
    assert_eq!(found(&shown, None), Err("not_open"));
}

/// A panel that counts how often it is looked for.
struct Counted(AtomicUsize, bool);

impl Panel for Counted {
    fn name(&self) -> &'static str {
        "counted"
    }

    fn locate(&self, _: &Context) -> Result<PanelPlace, NotFound> {
        self.0.fetch_add(1, Ordering::Relaxed);
        Err(NotFound::because("not_open"))
    }

    fn only_when_needed(&self) -> bool {
        self.1
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[]
    }
}

#[test]
fn it_is_not_even_looked_for_while_nobody_needs_it() {
    let shown = on_its_ground(&plain(600, 800), AT, &whole(ITEMS));
    let read = |panels: &[&dyn Panel], needed: Option<&'static str>| {
        let asked = Asked { browser: false, letters: LetterSet::Crossover, kept: None, panels };
        analyse_wanted(&shown, &asked, Wanted { needed: Some(&needed.into_iter().collect()), ..Wanted::default() }, &mut |_| ()).analysis
    };
    for (only_when_needed, times) in [(true, 1), (false, 2)] {
        let counted = Counted(AtomicUsize::new(0), only_when_needed);
        read(&[&counted], None);
        read(&[&counted], Some("counted"));
        assert_eq!(counted.0.into_inner(), times);
    }
    let (without, with) = (read(ONLY, None), read(ONLY, Some("to_sell")));
    assert_eq!((without.readings["to_sell"].reason, without.areas.len()), ("not_needed", 0));
    assert!(with.readings["to_sell"].value.is_some());
}

// The recordings

fn data_folder() -> PathBuf {
    std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), PathBuf::from)
}

fn recordings() -> Option<PathBuf> {
    Some(data_folder().join("recordings")).filter(|folder| folder.join("to-sell-items/frames").is_dir())
}

fn opened(path: &Path) -> Pixels {
    let mut reader = png::Decoder::new(BufReader::new(File::open(path).unwrap())).read_info().unwrap();
    let mut values = vec![0; reader.output_buffer_size().unwrap()];
    let info = reader.next_frame(&mut values).unwrap();
    let pixels = match (info.color_type, info.bit_depth) {
        (png::ColorType::Rgb, png::BitDepth::Eight) => values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect(),
        (png::ColorType::Rgba, png::BitDepth::Eight) => values.as_chunks().0.iter().map(|[red, green, blue, _]| [*blue, *green, *red]).collect(), // from a browser
        other => panic!("{other:?}"),
    };
    Pixels::new(info.height as usize, info.width as usize, pixels).unwrap()
}

/// With fewer pictures a test that looks for the window in all of them has looked at nothing, for example since they have other names than it knows.
const ENOUGH: usize = 100;

/// The numbers of a recording's pictures, each with its file.
fn pictures(folder: &Path) -> Vec<(usize, PathBuf)> {
    let files = std::fs::read_dir(folder.join("frames")).unwrap().map(|one| one.unwrap().path());
    let mut found: Vec<_> =
        files.filter(|path| path.extension().is_some_and(|end| end == "png")).map(|path| (path.file_stem().unwrap().to_str().unwrap().parse().unwrap(), path)).collect();
    found.sort();
    found
}

/// `cargo test -p leafpeek-reader --test to_sell -- --ignored it_is_found`. What the window looks like is held by the made pictures above.
#[test]
#[ignore = "it needs the owner's recordings to-sell-items, to-sell-bundle and to-sell-equipment"]
fn it_is_found_in_the_owner_s_recordings_and_nowhere_else() {
    let folder = recordings().unwrap();
    type Numbers = std::ops::RangeInclusive<usize>;
    let expected: [(&str, &[Numbers], Numbers); 3] =
        [("to-sell-items", &[13..=23, 47..=83, 132..=155], 47..=83), ("to-sell-bundle", &[16..=85], 16..=26), ("to-sell-equipment", &[45..=88, 141..=159], 0..=0)];
    for (name, open, off) in expected {
        let (mut shown, mut without_the_box) = (BTreeSet::new(), BTreeSet::new());
        for (number, path) in pictures(&folder.join(name)) {
            let Ok((_, value)) = found(&opened(&path)) else { continue };
            shown.insert(number);
            assert!(value.bundle.is_some(), "{name} {number}");
            if value.bundle == Some(false) {
                without_the_box.insert(number);
            }
        }
        let numbers: BTreeSet<usize> = open.iter().cloned().flatten().collect();
        assert_eq!(shown, numbers, "{name}");
        assert_eq!(without_the_box, off.filter(|number| *number > 0).collect(), "{name}");
    }
}

/// Every picture that `leafpeek browser-check` kept on this computer, but LeafPeek's own captures beside them, whose names end in `-own`. How many show the window is known only where all 400 pictures of one evening are there: the 49 are of 19 December 2026, from Chrome on Windows, and nobody knew that the window is in them.
#[test]
#[ignore = "it needs the owner's pictures from a browser, player-shops-20261219-*"]
fn it_is_found_in_the_owner_s_pictures_from_a_browser_and_nowhere_else() {
    let folders = std::fs::read_dir(data_folder().join("browser-check")).unwrap().map(|one| one.unwrap().path()).filter(|path| path.is_dir());
    let (mut all, mut open, mut told_of_the_box, mut counted) = (0, 0, 0, false);
    for folder in folders {
        let files = std::fs::read_dir(&folder).unwrap().map(|one| one.unwrap().path());
        let is_own = |path: &PathBuf| path.file_stem().is_some_and(|name| name.to_string_lossy().ends_with("-own"));
        let files: Vec<_> = files.filter(|path| path.extension().is_some_and(|end| end == "png") && !is_own(path)).collect();
        counted |= folder.ends_with("player-shops-20261219-123426") && files.len() == 400;
        all += files.len();
        for path in files {
            let Ok((_, value)) = told(&read_with(&opened(&path), true, WITH_THE_BAR)) else { continue };
            open += 1;
            told_of_the_box += usize::from(value.bundle.is_some());
        }
    }
    println!("{all} pictures, {open} with the window, its box told in {told_of_the_box}");
    assert!(all >= ENOUGH, "only {all} pictures from a browser are here, which says nothing");
    assert!(open > 0, "none of the {all} pictures shows the window, so nothing was looked at");
    assert_eq!(told_of_the_box, open);
    if counted {
        assert_eq!(open, 49);
    } else {
        println!("the 400 pictures of 19 December 2026 are not here, so nobody knows how many it should be");
    }
}

/// Counts for other recordings of the window, whose names stand in `LEAFPEEK_TO_SELL` with commas between:
/// `cargo test -p leafpeek-reader --test to_sell -- --ignored --nocapture these_recordings`. It fails where the window's title or the words beside the box are there
/// nearly and not exactly: the pictures of the template then do not fit this computer's game.
#[test]
#[ignore = "it needs recordings, named in LEAFPEEK_TO_SELL"]
fn these_recordings_show_it() {
    let names = std::env::var("LEAFPEEK_TO_SELL").unwrap_or_else(|_| panic!("LEAFPEEK_TO_SELL must name the recordings"));
    let folder = data_folder().join("recordings");
    let file = TO_SELL.colours();
    let finder = |[from, height, width, ..]: [usize; 5]| Finder::new(file.view().cut(Area { top: from, left: 0, height, width }).copied(), None).unwrap();
    let finders = [finder(TITLE), finder(BESIDE_THE_BOX)];
    let (mut only_nearly, mut in_all) = (0, 0);
    for name in names.split(',') {
        let (mut all, mut open, mut on, mut off, mut times, mut before) = (0, 0, 0, 0, 0, false);
        for (_, path) in pictures(&folder.join(name.trim())) {
            let pixels = opened(&path);
            let now = told(&read_with(&pixels, false, WITH_THE_BAR));
            all += 1;
            open += usize::from(now.is_ok());
            times += usize::from(now.is_ok() && !before);
            before = now.is_ok();
            match now {
                Ok((_, value)) => {
                    on += usize::from(value.bundle == Some(true));
                    off += usize::from(value.bundle == Some(false));
                }
                Err(_) => {
                    let normal = decided_start(&pixels, true).pixels;
                    only_nearly += usize::from(finders.iter().any(|finder| finder.near(normal.view(), 100.0, ROUGH).is_some()));
                }
            }
        }
        println!("{all} pictures, {open} with the window, its box on {on}, off {off}, {times} openings");
        assert!(all > 0, "{name} has no pictures");
        in_all += open;
    }
    assert!(in_all > 0, "none of these recordings shows the window");
    println!("{only_nearly} pictures have its words nearly, but not exactly");
    assert_eq!(only_nearly, 0);
}

/// `cargo test -p leafpeek-reader --test to_sell -- --ignored --nocapture no_other`, since it takes some minutes.
#[test]
#[ignore = "it reads every other recording"]
fn no_other_recording_shows_it() {
    let one_with_it = recordings().unwrap().join("to-sell-items/frames/000047.png");
    assert!(read(&opened(&one_with_it), false).areas.contains_key("to_sell"), "it is not even found where it is");
    let (mut looked, mut shown) = (0, Vec::new());
    for folder in std::fs::read_dir(recordings().unwrap()).unwrap().map(|one| one.unwrap().path()) {
        let name = folder.file_name().unwrap().to_string_lossy().into_owned();
        if name.starts_with("to-sell-") || !folder.join("frames").is_dir() {
            continue;
        }
        for (number, path) in pictures(&folder) {
            looked += 1;
            if read(&opened(&path), false).areas.contains_key("to_sell") {
                shown.push((name.clone(), number));
            }
        }
    }
    println!("{looked} pictures of other recordings");
    assert!(looked >= ENOUGH, "only {looked} pictures of other recordings are here, which says nothing");
    assert_eq!(shown, []);
}

/// How long the search takes with the title in sight, with the title covered, and without the window. Not a check, since it depends on the computer:
/// `cargo test --release -p leafpeek-reader --test to_sell -- --ignored --nocapture`.
#[test]
#[ignore = "it measures, and needs the recordings"]
fn how_long_the_search_takes() {
    let folder = recordings().unwrap().join("to-sell-items/frames");
    let (shown, without) = (opened(&folder.join("000047.png")), opened(&folder.join("000030.png")));
    let ((x, y), _) = found(&shown).unwrap();
    let covered = laid(&shown, plain(32, 32).view(), y - 10, x + 20);
    assert!(found(&covered).is_ok() && found(&without).is_err());
    for (name, pixels) in [("title in sight", &shown), ("title covered", &covered), ("no window", &without)] {
        let mut times: Vec<f64> = (0..200)
            .map(|_| {
                let start = Instant::now();
                std::hint::black_box(read(pixels, false));
                start.elapsed().as_secs_f64() * 1000.0
            })
            .collect();
        times.sort_by(f64::total_cmp);
        println!("{name}: {:.2} ms (median of 200), {:.2} ms at most in 95 of 100", times[100], times[190]);
    }
}
