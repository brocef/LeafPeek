//! Reads one panel in a drawn picture as a browser sends it, with the interface doubled. The status bar, by which the program tells that size, is not in such a picture,
//! so the size is given here.

use std::cell::Cell;

use leafpeek_reader::panels::{Context, Panel, PanelPlace};
use picture::sent::{Sender, sent};
use picture::{Area, LetterSet, Pixels, halved};
use types::Value;

/// Where the panel is, and the first value that its reader gives, or the reason why the panel is not there. `None` as the way: at normal size, as it was drawn.
pub fn read(drawn: &Pixels, panel: &dyn Panel, way: Option<(Sender, (usize, usize))>) -> Result<((i64, i64), Value), &'static str> {
    let whole = way.map_or_else(
        || drawn.clone(),
        |(sender, (down, across))| {
            let sent = sent(drawn.view(), sender, (down, across));
            halved(sent.view().cut(Area { top: down, left: across, height: 2 * drawn.height(), width: 2 * drawn.width() }))
        },
    );
    let (pointer, refused, shop) = (Cell::new(None), Cell::new(None), Cell::default());
    let letters = if way.is_some_and(|(sender, _)| sender == Sender::Windows) { LetterSet::Windows } else { LetterSet::Crossover };
    let context = Context { browser: true, letters, whole: whole.view(), start: way.map(|(_, start)| start), kept: None, pointer: &pointer, refused: &refused, shop: &shop };
    let PanelPlace { x, y } = panel.locate(&context).map_err(|why| why.reason)?;
    let reader = panel.readers()[0];
    let spec = reader.area();
    let area = whole.view().cut(Area { top: usize::try_from(y).unwrap(), left: usize::try_from(x).unwrap(), height: spec.height as usize, width: spec.width as usize });
    Ok(((x, y), reader.read(area, &context).unwrap().remove(0).value.unwrap()))
}
