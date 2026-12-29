//! A player's shop is found by its coin alone. While something hides the coin, and another mark of the shop still stands where it was, the engine says so.

use std::path::Path;
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_engine::inputs::PushInput;
use leafpeek_engine::seen::Around;
use leafpeek_engine::{Engine, GameWindow, Log, Look, Observation, Options, Picture, png_files};
use picture::Pixels;
use system::{Rect, Size};

/// The coin, the button SELLER INFO, and the two arrows of the scroll bar: column, row, width and height in the shop's window.
const COIN: (usize, usize, usize, usize) = (105, 128, 30, 26);
const OTHERS: [(usize, usize, usize, usize); 3] = [(142, 60, 80, 18), (204, 154, 25, 13), (204, 380, 25, 13)];

fn show(engine: &Engine, time: f64, pixels: &Arc<Pixels>) -> Vec<(&'static str, &'static str)> {
    let drawing = Size { width: pixels.width() as u32, height: pixels.height() as u32 };
    let screen = Rect { x: 0.0, y: 0.0, width: drawing.width.into(), height: drawing.height.into() };
    let window = GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None };
    let look = Look::Picture(Picture { window, pixels: pixels.clone(), again: false, parts: None, surface: None });
    engine.take(|| Ok(Some(Observation { time, look })));
    let looked = engine.state().now().looked;
    looked.unread.iter().filter(|one| one.reader == "player_shop" && one.part == "window").map(|one| (one.part, one.code)).collect()
}

#[test]
fn a_hidden_coin_is_told_until_every_mark_is_gone() -> Result<(), String> {
    let files = Arc::new(Memory::new(|| 0.0));
    let read = files.clone();
    let around = Around { files, read: Arc::new(move |path| read.read(path)), now: Arc::new(String::new), log: Log::to(|_, _| ()) };
    let engine = Engine::new(Arc::new(PushInput::new(Arc::new(|| 0.0), 2, None)), Options::new(around))?;
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures/story-panels-003-own-mac.png");
    let open = png_files::decoded(&std::fs::read(path).map_err(|error| error.to_string())?).ok_or("it is no picture")?;
    let without = |corner: (usize, usize), parts: &[(usize, usize, usize, usize)]| {
        let mut pixels = open.clone();
        for (left, top, width, height) in parts {
            (0..*height).for_each(|row| pixels.row_mut(corner.1 + top + row).iter_mut().skip(corner.0 + left).take(*width).for_each(|pixel| *pixel = [20, 90, 160]));
        }
        Arc::new(pixels)
    };
    assert_eq!(show(&engine, 1.0, &Arc::new(open.clone())), []);
    let looked = engine.state().now().looked;
    let area = looked.area("player_shop").ok_or("the picture has no shop")?;
    let corner = (usize::try_from(area.x).unwrap_or_default(), usize::try_from(area.y).unwrap_or_default());
    let all: Vec<_> = [COIN].into_iter().chain(OTHERS).collect();
    let (hidden, gone) = (without(corner, &[COIN]), without(corner, &all));
    // For as long as it lasts, and again after the shop came back
    let told = [("window", "coin_hidden")];
    assert_eq!(show(&engine, 1.5, &hidden), told);
    assert_eq!(show(&engine, 2.0, &hidden), told);
    assert_eq!(show(&engine, 2.5, &Arc::new(open.clone())), []);
    assert_eq!(show(&engine, 3.0, &hidden), told);
    // Once nothing stands there the shop is gone, also when a mark comes back
    assert_eq!(show(&engine, 3.5, &gone), []);
    assert_eq!(show(&engine, 4.0, &hidden), []);
    Ok(())
}
