//! What is drawn: cards, the dock, notices, a plugin's shapes on the game, and the settings window.

use look::{Step, Tone};
use overlay::settings_window::{Controls, ListedGroup, ListedPlugin, SettingsWindow};
use overlay::{Card, CardView, Cards, DockDot, DockItem, KeepOut, Notice, Rect, Sizes};
use system::{Action, Drag, Dragged, Shape};
use types::ui::format::Zone;

use super::made::{asked, icon, measure, rect, shape, shapes};
use super::{Json, Object, count, list, number, numbers, text, truth, whole};

/// The time of day from which ages are counted.
const WALL: f64 = 1_780_000_000.25;

fn sizes(given: &Json) -> Result<Sizes, String> {
    Ok(Sizes::new(number(given, "scale")?, number(given, "text_size")?))
}

fn read(name: &str, given: &Json) -> types::ui::Read {
    types::ui::read(&Object::new().with(name, given.clone()).into(), &|_| None)
}

pub fn card(given: &Json) -> Result<Json, String> {
    let sizes = sizes(given)?;
    let ahead = |_| Some(19_800);
    let icons = truth(given, "icons")?;
    let cards = Cards::new(sizes.clone(), &measure, WALL, Zone::Ahead(&ahead), if icons { Some(&icon) } else { None });
    let card = Card::new("p", text(given, "title")?, false, &read("panel", given.get("parts").ok_or("no parts")?).panel, &cards);
    let at = given.get("at").and_then(Json::whole).and_then(|at| usize::try_from(at).ok());
    let view = CardView { cap: count(given, "cap")?, folded: truth(given, "folded")?, more_open: truth(given, "more_open")?, scroll: at };
    let [x, y, width] = numbers(given.get("place")).ok_or("no place")?;
    let height = card.height(&sizes, view.cap, view.folded, view.more_open);
    let drag = truth(given, "dragged")?.then(|| Drag { what: Dragged::Card("p".to_string()), x, y, scale: sizes.u });
    let place = Rect::new(x, y, card.width * width, height);
    let (drawn, used) = card.shapes(&cards, place, &view, count(given, "budget")?, drag);
    let lines = card.lines.iter().map(|line| {
        let first = [whole(line.units), line.height.into(), line.width.into(), line.starts.into(), whole(line.buttons)];
        first.into_iter().chain(line.of.iter().copied().map(whole)).collect::<Json>()
    });
    let (first, shown, most) = card.scroll_window(&sizes, view.cap, at.unwrap_or(0));
    let some = drawn.get(..6).unwrap_or(&drawn).to_vec();
    Ok(Object::new()
        .with("width", card.width)
        .with("units", whole(card.units()))
        .with("height", height)
        .with("used", whole(used))
        .with("in_sight", card.parts_in_sight(&sizes, &view).into_iter().map(whole).collect::<Json>())
        .with("lines", lines.collect::<Json>())
        .with("window", [first, shown, most].into_iter().map(whole).collect::<Json>())
        .with("shapes", shapes(&drawn))
        .with("dimmed", shapes(&overlay::dimmed(some)))
        .into())
}

pub fn game_shapes(given: &Json) -> Result<Json, String> {
    let read = read("shapes", given.get("given").ok_or("no shapes")?).shapes;
    let picture = numbers(given.get("picture")).map(|[width, height]| (width, height));
    Ok(shapes(&overlay::game_shapes(&read, &sizes(given)?, picture, &measure)))
}

pub fn dock(given: &Json) -> Result<Json, String> {
    let (sizes, x, y) = (sizes(given)?, number(given, "x")?, number(given, "y")?);
    let mut items = Vec::new();
    for item in list(given, "items") {
        let [kind, words, dot] = item.list().unwrap_or_default() else { return Err("an item is a kind, a text and a dot".to_string()) };
        let words = words.text().unwrap_or_default().to_string();
        let action = Action::ShowOrHide(words.clone());
        let shown = match dot.text() {
            Some("bad") => Some(DockDot::Bad),
            Some("warning") => Some(DockDot::Warning),
            Some("off") => Some(DockDot::Off),
            Some("folded") => Some(DockDot::Folded),
            Some("on") => Some(DockDot::On),
            _ => None,
        };
        items.push(match (kind.text(), shown) {
            (Some("grip"), dot) => DockItem::Grip { drag: dot.map(|_| Drag { what: Dragged::Dock, x, y, scale: sizes.u }), pace: None },
            (Some("divider"), _) => DockItem::Divider,
            (Some("quiet"), _) => DockItem::Quiet { text: words, action },
            // A plugin's chip too: up to version 0.3 it was one button with a dot, and the book has no other. That of today has its tests in `overlay`
            (_, dot) => DockItem::Button { text: words, action, dot },
        });
    }
    let (width, height) = overlay::dock_size(&items, &sizes, &measure);
    Ok(Object::new().with("size", vec![width, height]).with("shapes", shapes(&overlay::dock_shapes(&items, &sizes, &measure, x, y))).into())
}

pub fn notices(given: &Json) -> Result<Json, String> {
    let sizes = sizes(given)?;
    let notice = |one: &Json| {
        let [text, tone, left] = one.list()? else { return None };
        Some(Notice { text: text.text()?.to_string(), tone: Tone::from_name(tone.text()?)?, left: left.number() })
    };
    let Some(block) = overlay::notice_block(list(given, "notices").iter().filter_map(notice).collect(), &sizes, &measure) else { return Ok(Json::Null) };
    let drawn = overlay::notice_shapes(&block, &sizes, &measure, number(given, "x")?, number(given, "y")?);
    Ok(Object::new().with("size", vec![block.width, block.height]).with("shapes", shapes(&drawn)).into())
}

fn place(given: Option<&Json>) -> Option<Rect> {
    numbers(given).map(|[x, y, width, height]| Rect::new(x, y, width, height))
}

pub fn now_line(given: &Json) -> Result<Json, String> {
    let sizes = sizes(given)?;
    let line = overlay::now_line(text(given, "text")?, &sizes, &measure);
    let kept = |one: &Json| {
        let [at, name, dims] = one.list()? else { return None };
        Some(KeepOut { dims: dims.truth()?, ..KeepOut::new(place(Some(at))?, name.text()?) })
    };
    let keep: Vec<KeepOut> = list(given, "keep").iter().filter_map(kept).collect();
    let taken: Vec<Rect> = list(given, "taken").iter().filter_map(|one| place(Some(one))).collect();
    let [width, height] = numbers(given.get("picture")).ok_or("no picture")?;
    let at = overlay::now_place(&line, place(given.get("dock")).ok_or("no dock")?, place(given.get("notices")), &keep, &taken, &sizes, (width, height));
    let drawn = at.as_ref().map(|at| overlay::now_shapes(&line, &sizes, at.rect.x, at.rect.y)).unwrap_or_default();
    let at = at.map(|at| Json::List(vec![rect(at.rect), at.dimmed.into()]));
    Ok(Object::new().with("text", line.text.as_str()).with("size", vec![line.width, line.height]).with("place", at).with("shapes", shapes(&drawn)).into())
}

pub fn texts(given: &Json) -> Result<Json, String> {
    let (sizes, words, most) = (sizes(given)?, text(given, "text")?, number(given, "most")?);
    let font = sizes.font(Step::from_name(text(given, "step")?).ok_or("no such step")?);
    Ok(Object::new()
        .with("width", overlay::width(&measure, words, &font))
        .with("cut", overlay::cut(&measure, words, &font, most))
        .with("wrap", overlay::wrap(&measure, words, &font, most, count(given, "lines")?))
        .with("chip", overlay::chip_label(&sizes, &measure, given.get("short_title").and_then(Json::text), words))
        .into())
}

pub fn mark(given: &Json) -> Result<Json, String> {
    Ok(shapes(&overlay::mark_shapes(number(given, "x")?, number(given, "y")?, number(given, "side")?)))
}

fn plugin(given: &Json) -> Result<ListedPlugin, String> {
    let owned = |given: &Json, name: &str| text(given, name).map(str::to_string);
    let group = |group: &Json| Ok(ListedGroup { name: owned(group, "name")?, description: owned(group, "description")?, shown: truth(group, "shown")? });
    let groups = list(given, "groups").iter().map(group).collect::<Result<_, String>>()?;
    Ok(ListedPlugin {
        name: owned(given, "name")?,
        title: owned(given, "title")?,
        from_file: false, // the book is from before other people's plugins had a sign
        on: truth(given, "on")?,
        problem: owned(given, "problem")?,
        shown: truth(given, "shown")?,
        groups,
    })
}

/// Python's settings window counted letters and measured none: each was 0.62 of its height wide.
fn counted(text: &str, size: f64, _: look::Face, _: u16) -> f64 {
    text.chars().count() as f64 * 0.62 * size
}

pub fn settings_window(given: &Json) -> Result<Json, String> {
    let mut window = SettingsWindow::default();
    let mut found = Vec::new();
    for step in list(given, "steps") {
        let before: Vec<&str> = list(step, "before").iter().filter_map(Json::text).collect();
        match before.as_slice() {
            ["toggle"] => window.toggle(),
            ["open_at", name] => window.open_at(name),
            ["close"] => window.close(),
            _ => {}
        }
        let (left, top, scale) = (number(step, "left")?, number(step, "top")?, number(step, "scale")?);
        let plugins = list(step, "plugins").iter().map(plugin).collect::<Result<Vec<_>, _>>()?;
        let shown = step.get("controls").ok_or("no controls")?;
        let controls = Controls {
            text_size: number(shown, "text_size")?,
            delay: shown.get("delay").and_then(Json::whole).ok_or("no delay")?,
            capture: truth(shown, "capture")?,
            page: truth(shown, "page")?,
            capture_text: text(shown, "capture_text")?.to_string(),
            shut_down_text: text(shown, "shut_down_text")?.to_string(),
            notice: text(shown, "notice")?.to_string(),
            drag: Some(Drag { what: Dragged::SettingsWindow, x: left, y: top, scale }),
        };
        let dialog = window.dialog(left, top, scale, &plugins, &controls, &counted);
        let buttons: Vec<Action> = dialog.contents.iter().filter_map(|one| if let Shape::Button(button) = one { Some(button.action.clone()) } else { None }).collect();
        let press = |window: &mut SettingsWindow, action: &Action| {
            if let Action::Window(action) = action {
                window.act(action);
            }
        };
        let does = |action: &Action| {
            let mut after = window.clone();
            press(&mut after, action);
            let state = Json::List(vec![after.open.into(), after.chosen.clone().into(), whole(after.first), after.pressed().into()]);
            asked(action).into_iter().chain([state]).collect::<Json>()
        };
        let state = Json::List(vec![window.open.into(), window.chosen.clone().into(), whole(window.first)]);
        found.push(Object::new().with("dialog", shape(&dialog.into())).with("does", buttons.iter().map(does).collect::<Json>()).with("state", state).into());
        if let Some(number) = step.get("press").and_then(Json::whole)
            && let Some(action) = buttons.get(usize::try_from(number).unwrap_or(0) % buttons.len().max(1))
        {
            press(&mut window, action);
        }
    }
    Ok(Json::List(found))
}
