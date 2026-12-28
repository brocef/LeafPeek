//! The status bar's characters as ink, for learning them from labelled pictures (`leafpeek-dev build-templates`).

use picture::{Area, Mask, Pixels, View};

use super::{EXP, EXP_AREA, HP, HP_TEXT, LEVEL_AREA, LV, MP, MP_TEXT, expected_place, level_tiles, number_ink};
use crate::panels::{AreaSpec, PanelPlace};
use crate::scale::Source;

/// The three texts of numbers.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Text {
    Hp,
    Mp,
    Exp,
}

fn part<'a>(pixels: &'a Pixels, place: &PanelPlace, area: AreaSpec) -> View<'a> {
    let from = |start: i64, more: i64| usize::try_from(start + more).unwrap_or(usize::MAX);
    let size = |length: i64| usize::try_from(length).unwrap_or_default();
    pixels.view().cut(Area { top: from(place.y, area.y), left: from(place.x, area.x), height: size(area.height), width: size(area.width) })
}

/// The ink of a text of numbers in a picture whose status bar is here.
pub fn numbers(pixels: &Pixels, place: &PanelPlace, text: Text) -> Mask {
    let area = match text {
        Text::Hp => HP_TEXT.area,
        Text::Mp => MP_TEXT.area,
        Text::Exp => EXP_AREA,
    };
    number_ink(part(pixels, place, area))
}

/// Where the level's badge is in the picture.
pub fn level_part(place: &PanelPlace) -> (i64, i64, i64, i64) {
    (place.x + LEVEL_AREA.x, place.y + LEVEL_AREA.y, LEVEL_AREA.width, LEVEL_AREA.height)
}

/// The ink of the level's two tiles; None unless there are exactly two whole ones.
pub fn level(pixels: &Pixels, place: &PanelPlace) -> Option<[Mask; 2]> {
    level_tiles(part(pixels, place, LEVEL_AREA))
}

/// The bar's four labels, by the names of their files, cut from where they usually are.
pub fn labels(pixels: &Pixels) -> [(&'static str, Pixels); 4] {
    let (x, y) = expected_place(Source::Whole(pixels.view()));
    [("lv", &LV), ("hp", &HP), ("mp", &MP), ("exp", &EXP)].map(|(name, label)| {
        let (width, height) = (label.picture.width() as i64, label.picture.height() as i64);
        let area = AreaSpec { x: label.x, y: label.y, width, height, cut: true };
        (name, part(pixels, &PanelPlace { x, y }, area).copied())
    })
}
