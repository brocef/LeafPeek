//! The full minimap's title as ink, for learning its letters (`leafpeek-dev minimap-font`).

use picture::{LetterSet, Mask, Pixels};

use super::{Minimap, State, places, state, title_lines};
use crate::analysis::{Asked, analyse_in_steps, corner, interface};
use crate::line_ink as ink;
use crate::panels::{Fault, Panel};
use picture::Area;

/// The title's two lines in one of the game's own pictures; None when that does not show the full minimap. Follows `lines_of` in
/// `leafpeek/tools/minimap_font.py`.
pub fn full_title(pixels: &Pixels) -> Result<Option<[Mask; 2]>, Fault> {
    static ALONE: &[&dyn Panel] = &[&Minimap];
    let asked = Asked { browser: false, letters: LetterSet::Crossover, kept: None, panels: ALONE };
    let found = analyse_in_steps(pixels, &asked, &mut |_| ());
    let Some(area) = found.areas.get("minimap") else { return Ok(None) };
    let (picture, (left, top)) = (interface(pixels, area), corner(area));
    let size = |length: i64| usize::try_from(length / area.scale.max(1)).unwrap_or_default();
    let (Ok(left), Ok(top)) = (usize::try_from(left), usize::try_from(top)) else { return Ok(None) };
    let part = picture.view().cut(Area { top, left, height: size(area.height), width: size(area.width) });
    let [at] = *places(part, false)? else { return Ok(None) };
    if state(part, at, false) != Some(State::Full) {
        return Ok(None);
    }
    Ok(title_lines(part, at)?.map(|lines| lines.map(|line| ink::mask(&line))))
}
