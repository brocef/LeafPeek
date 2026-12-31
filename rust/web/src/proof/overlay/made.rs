//! What the cases of the overlay share with Python (`tools/answers_overlay_parts/made.py`): a made measure of text, and shapes as JSON.

use std::sync::Arc;

use look::Face;
use overlay::Rect;
use picture::Pixels;
use system::{Action, Drag, Dragged, FromPlugin, Shape, WindowAction};

use super::{Json, Object, whole};

/// How wide a text is drawn, by a rule that every computer follows alike.
pub fn measure(text: &str, size: f64, face: Face, weight: u16) -> f64 {
    let letters = text.chars().map(|letter| if face == Face::Mono { 6 } else { 3 + u64::from(letter) % 6 }).sum::<u64>();
    (letters * (1000 + u64::from(weight))) as f64 * size / 14000.0
}

/// A made picture of an item; none for each fifth.
pub fn icon(item: i64) -> Option<Arc<Pixels<4>>> {
    let (height, width) = match item {
        9001 => (100, 1),
        9002 => (1, 100),
        _ => (usize::try_from(10 + item % 31).ok()?, usize::try_from(12 + item % 23).ok()?),
    };
    let value = if height.min(width) == 1 { 7 } else { u8::try_from(item % 256).ok()? };
    (item % 5 != 0).then(|| Arc::new(Pixels::by_rows(height, width, |_, row| row.fill([value; 4]))))
}

pub fn rect(rect: Rect) -> Json {
    Json::from(vec![rect.x, rect.y, rect.width, rect.height])
}

fn words(name: &str, rest: impl IntoIterator<Item = Json>) -> Json {
    std::iter::once(name.into()).chain(rest).collect()
}

fn action(action: &Action) -> Json {
    match action {
        Action::Nothing | Action::Capture | Action::ToggleSettings | Action::ToggleDrawings | Action::Window(_) => Json::Null,
        Action::FromPlugin(FromPlugin::Click { plugin, id }) => words("click", [plugin.as_str().into(), id.as_str().into()]),
        Action::Fold(card) => words("fold", [card.as_str().into()]),
        Action::MoreOrFewer(card) => words("more", [card.as_str().into()]),
        Action::Scroll { card, lines, most } => words("scroll", [card.as_str().into(), (*lines).into(), whole(*most)]),
        Action::ShowOrHide(name) | Action::SettingsAt(name) => words("chip", [name.as_str().into()]),
        Action::OpenSettings => words("open_settings", []),
    }
}

/// What a button of the settings window asks of the host.
pub fn asked(action: &Action) -> Vec<Json> {
    let action = match action {
        Action::Capture => return vec![words("capture", [])],
        Action::Window(action) => action,
        _ => return Vec::new(),
    };
    vec![match action {
        WindowAction::Close | WindowAction::Choose(_) | WindowAction::ScrollList(_) => return Vec::new(),
        WindowAction::Show { plugin, group, shown } => words("show", [plugin.as_str().into(), group.clone().into(), (*shown).into()]),
        WindowAction::Start { plugin, on } => words("start", [plugin.as_str().into(), (*on).into()]),
        WindowAction::Open { what, owner } => words("open", [what.word().into(), owner.as_str().into()]),
        WindowAction::Resize(factor) => words("resize", [(*factor).into()]),
        WindowAction::SetDelay(change) => words("delay", [(*change).into()]),
        WindowAction::HideAll => words("hide_all", []),
        WindowAction::ShutDown => words("shut_down", []),
    }]
}

fn drag(drag: &Drag) -> Json {
    let what = match &drag.what {
        Dragged::Dock => "dock",
        Dragged::SettingsWindow => "window",
        Dragged::Card(_) => "card",
    };
    let card = if let Dragged::Card(name) = &drag.what { Some(name.as_str().into()) } else { None };
    words(what, card.into_iter().chain([drag.x.into(), drag.y.into(), drag.scale.into()]))
}

/// A shape without what is empty or as usual, as Python's side writes it.
pub fn shape(one: &Shape) -> Json {
    let mut found = Object::new();
    let usual = |name: &str| match name {
        "opacity" | "border_opacity" | "border_width" | "ring_width" => Some(1.0),
        "dash" | "line" | "large" | "small" => Some(0.0),
        "weight" => Some(500.0),
        _ => None,
    };
    let mut add = |name: &str, value: Json| {
        let empty = match &value {
            Json::Null | Json::Bool(false) => true,
            Json::Text(text) => text.is_empty(),
            Json::List(list) => list.is_empty(),
            other => other.number().is_some() && other.number() == usual(name),
        };
        if !empty {
            found.set(name, value);
        }
    };
    let colour = |colour: Option<system::Colour>| colour.map(|colour| colour.to_string()).into();
    let mut kind = |name: &str, places: &[(&str, f64)]| {
        add("kind", name.into());
        places.iter().for_each(|(name, place)| add(name, (*place).into()));
    };
    match one {
        Shape::Outline(one) => {
            kind("Box", &[("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
            add("colour", colour(Some(one.colour)));
            add("thickness", one.thickness.into());
            add("dash", one.dash.into());
            add("opacity", one.opacity.into());
        }
        Shape::Line(one) => {
            kind("Line", &[("x1", one.x1), ("y1", one.y1), ("x2", one.x2), ("y2", one.y2)]);
            add("colour", colour(Some(one.colour)));
            add("thickness", one.thickness.into());
            add("dash", one.dash.into());
            add("opacity", one.opacity.into());
        }
        Shape::Text(one) => {
            kind("Text", &[("x", one.x), ("y", one.y)]);
            add("text", one.text.as_str().into());
            add("colour", colour(Some(one.colour)));
            add("size", one.size.into());
            add("right", one.right.into());
            add("background", colour(one.background));
            add("face", one.face.name().into());
            add("weight", f64::from(one.weight).into());
            add("backed", one.backed.into());
            add("line", one.line.into());
            add("opacity", one.opacity.into());
        }
        Shape::RoundedBox(one) => {
            kind("RoundedBox", &[("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
            add("fill", colour(one.fill));
            add("opacity", one.opacity.into());
            add("large", one.large.into());
            add("small", one.small.into());
            add("border", colour(one.border));
            add("border_width", one.border_width.into());
            add("border_opacity", one.border_opacity.into());
        }
        Shape::Dot(one) => {
            kind("Dot", &[("x", one.x), ("y", one.y), ("diameter", one.diameter)]);
            add("fill", colour(one.fill));
            add("opacity", one.opacity.into());
            add("ring", colour(one.ring));
            add("ring_width", one.ring_width.into());
        }
        Shape::Picture(one) => {
            kind("Picture", &[("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
            let first = one.pixels.view().row(0).first().copied().unwrap_or_default();
            let size = [one.pixels.height(), one.pixels.width()].map(whole);
            add("pixels", size.into_iter().chain(first.map(|value| i64::from(value).into())).collect());
            add("opacity", one.opacity.into());
        }
        Shape::Button(one) => {
            kind("Button", &[("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
            add("text", one.text.as_str().into());
            add("action", action(&one.action));
            add("size", one.size.into());
            add("drag", one.drag.as_ref().map(drag).into());
            add("detail", one.detail.as_str().into());
            add("face", one.face.name().into());
            add("weight", f64::from(one.weight).into());
            add("drawn", shapes(&one.drawn));
        }
        Shape::Dialog(one) => {
            kind("Dialog", &[("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
            add("contents", shapes(&one.contents));
            add("framed", one.framed.into());
        }
        Shape::ScrollArea(one) => {
            kind("ScrollArea", &[("x", one.x), ("y", one.y), ("width", one.width), ("height", one.height)]);
            add("wheel", words("wheel", [one.wheel.card.as_str().into(), whole(one.wheel.most)]));
        }
    }
    found.into()
}

pub fn shapes(all: &[Shape]) -> Json {
    all.iter().map(shape).collect()
}
