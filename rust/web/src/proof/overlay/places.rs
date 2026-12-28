//! Where everything stands through many pictures, and where a shared picture lies.

use std::rc::Rc;

use overlay::placing::{bare, place};
use overlay::{CardBox, KeepOut, Layout, Placed, Rect, Sizes, ToPlace, beside_the_minimap, finite, keep_out, view_areas};
use system::{GameWindow, Size};

use super::made::rect;
use super::{Json, Object, count, list, number, numbers, text, truth, whole};

fn placed(one: &Placed) -> Json {
    Json::List(vec![rect(one.rect), one.dimmed.into(), whole(one.cap), one.folded.into(), one.opened.into()])
}

fn card(given: &Json) -> Result<CardBox<'static>, String> {
    let (units, folded) = (count(given, "units")?, truth(given, "folded")?);
    let (bar, line, foot) = (number(given, "bar")?, number(given, "line")?, number(given, "foot")?);
    let height = move |cap: usize, opened: bool| {
        if folded {
            return bar;
        }
        let shown = units.min(cap.max(1));
        bar + 10.0 + shown as f64 * line + if opened || units > shown { foot } else { 0.0 }
    };
    Ok(CardBox {
        name: text(given, "name")?.to_string(),
        width: number(given, "width")?,
        height: Rc::new(move |cap| height(cap, false)),
        open_height: Rc::new(move |cap| height(cap, true)),
        units,
        folded,
        more_open: truth(given, "more_open")?,
        dragged: numbers(given.get("dragged")).map(|[x, y]| (x, y)),
        unfold: truth(given, "unfold")?,
    })
}

/// A card of a test in Python, whose heights at each cap were written down.
fn written_card(given: &Json) -> Result<CardBox<'static>, String> {
    let heights = |name: &str| -> Rc<dyn Fn(usize) -> f64> {
        let heights: Vec<f64> = list(given, name).iter().filter_map(Json::number).collect();
        Rc::new(move |cap| heights.get(cap).or(heights.last()).copied().unwrap_or(f64::NAN))
    };
    Ok(CardBox {
        name: text(given, "name")?.to_string(),
        width: number(given, "width")?,
        height: heights("heights"),
        open_height: heights("open_heights"),
        units: count(given, "units")?,
        folded: truth(given, "folded")?,
        more_open: truth(given, "more_open")?,
        dragged: numbers(given.get("dragged")).map(|[x, y]| (x, y)),
        unfold: truth(given, "unfold")?,
    })
}

/// What the tests in Python gave to `Layout.place` (`tools/answers_overlay_parts/recorded.py`).
pub fn placements(given: &Json) -> Result<Json, String> {
    let mut memory = Layout::default();
    let place = |step: &Json| -> Result<Json, String> {
        let pair = |name: &str| numbers(step.get(name)).map(|[one, other]| (one, other));
        let area = |given: Option<&Json>| numbers(given).map(|[x, y, width, height]| Rect::new(x, y, width, height));
        let keep = list(step, "keep").iter().map(|one| match one.list() {
            Some([at, name, dims, dims_dragged]) => {
                Some(KeepOut { rect: area(Some(at))?, name: name.text()?.to_string(), dims: dims.truth()?, dims_dragged: dims_dragged.truth()? })
            }
            _ => None,
        });
        let at = memory.place(&ToPlace {
            picture: pair("picture").ok_or("no picture")?,
            keep: &keep.collect::<Option<Vec<_>>>().ok_or("an area is not understood")?,
            sizes: &Sizes::new(number(step, "scale")?, number(step, "text_size")?),
            dock: pair("dock").ok_or("no dock")?,
            dock_dragged: pair("dock_dragged"),
            minimap_right: step.get("minimap_right").and_then(Json::number),
            notices: pair("notices"),
            cards: &list(step, "cards").iter().map(written_card).collect::<Result<Vec<_>, _>>()?,
            window: area(step.get("window")),
            now: number(step, "now")?,
        });
        let cards = at.cards.iter().map(|(name, one)| (name.as_str(), placed(one))).collect::<Object>();
        Ok(Object::new().with("dock", placed(&at.dock)).with("notices", at.notices.as_ref().map(placed)).with("cards", cards).into())
    };
    list(given, "steps").iter().map(place).collect::<Result<Vec<Json>, String>>().map(Json::List)
}

pub fn layout(given: &Json) -> Result<Json, String> {
    let mut memory = Layout::default();
    let mut found = Vec::new();
    for step in list(given, "steps") {
        let (view, now) = (step.get("view").ok_or("no view")?, number(step, "now")?);
        let pair = |name: &str| numbers(step.get(name)).map(|[one, other]| (one, other));
        let picture = pair("picture").ok_or("no picture")?;
        let sizes = Sizes::new(number(step, "scale")?, number(step, "text_size")?);
        let shown = |name: &str| view.get(name).and_then(finite);
        let seen = view_areas(view);
        let (areas, minimap_right) = memory.steady.update(&seen, shown("minimap_right"), now);
        let held = memory.minimap_picture.update(seen.get("minimap").copied(), shown("minimap_right"), shown("minimap_bottom"), &sizes, picture, now);
        let keep = keep_out(shown("status_bar"), &sizes, picture, &areas, minimap_right, held);
        let cards = list(step, "cards").iter().map(card).collect::<Result<Vec<_>, _>>()?;
        let window = numbers(step.get("window")).map(|[x, y, width, height]| Rect::new(x, y, width, height));
        let (dock, dock_dragged, notices) = (pair("dock").ok_or("no dock")?, pair("dock_dragged"), pair("notices"));
        let at = memory.place(&ToPlace { picture, keep: &keep, sizes: &sizes, dock, dock_dragged, minimap_right, notices, cards: &cards, window, now });
        let kept = keep.iter().map(|one| Json::List(vec![rect(one.rect), one.name.as_str().into(), one.dims.into(), one.dims_dragged.into()]));
        let answer = Object::new()
            .with("keep", kept.collect::<Json>())
            .with("beside", beside_the_minimap(&keep, minimap_right, &sizes).iter().map(|one| rect(one.rect)).collect::<Json>())
            .with("dock", placed(&at.dock))
            .with("notices", at.notices.as_ref().map(placed))
            .with("cards", at.cards.iter().map(|(name, one)| (name.as_str(), placed(one))).collect::<Object>());
        found.push(answer.into());
    }
    Ok(Json::List(found))
}

/// Whether the mouse is in an area, at each of these points.
pub fn holds(given: &Json) -> Result<Json, String> {
    let area = numbers(given.get("area")).map(|[x, y, width, height]| Rect::new(x, y, width, height)).ok_or("no area")?;
    Ok(list(given, "points").iter().map(|point| Json::from(area.holds(numbers(Some(point)).map(|[x, y]| (x, y))))).collect())
}

pub fn shared_place(given: &Json) -> Result<Json, String> {
    let window = given.get("window").ok_or("no window")?;
    let area = |name: &str| numbers(window.get(name)).map(|[x, y, width, height]| system::Rect { x, y, width, height });
    let [width, height] = numbers(window.get("drawing")).ok_or("no drawing")?;
    let drawing = Size { width: width as u32, height: height as u32 };
    let window = GameWindow { id: 1, owner: "a".to_string(), title: "b".to_string(), screen: area("screen").ok_or("no screen")?, drawing, frame: area("frame") };
    let scale = given.get("scale").and_then(Json::number);
    let view = given.get("view").filter(|view| !view.is_null());
    let found = place(&window, scale, view.unwrap_or(&Object::new().into()));
    let screen = found.window.screen;
    let drawing = found.window.drawing;
    Ok(Object::new()
        .with("screen", vec![screen.x, screen.y, screen.width, screen.height])
        .with("drawing", vec![i64::from(drawing.width), i64::from(drawing.height)])
        .with("notice", found.notice)
        .with("settling", found.settling)
        .with("bare", bare(view, &window, scale))
        .into())
}
