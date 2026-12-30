//! What the overlay draws for a view. Follows the second half of `Screen` in `leafpeek/host/screen.py`.

use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;

use around::locked;
use look::Tone;
use overlay::settings_window::{self, Controls, ListedGroup, ListedPlugin};
use overlay::sign::problem_of;
use overlay::{
    Ask, Card, CardBox, CardView, Cards, DockChip, DockDot, DockItem, KeepOut, Measure, Mistake, Notice, Placed, Power, Rect, Sizes, ToPlace, beside_the_minimap, chip_label,
    dimmed, dock_shapes, dock_size, dock_x, finite, fit_dock, game_shapes, keep_out, notice_block, notice_shapes, now_line, now_place, now_shapes, ordered, view_areas,
};
use system::{Action, Drag, Dragged, Shape, WindowAction};
use types::ui::check::{MOST_BUTTONS, SHORT_TITLE};
use types::ui::format::Zone;
use types::ui::{groups_of, numbers_of, read};
use types::{Json, Object};

use super::{InDock, NO_PICTURE, REPORT_KEPT, Report, Screen, Shown, TOOLBAR, WINDOW};

/// Seconds between two messages with the text size to a host that does not know it yet.
const SAY_AGAIN: f64 = 1.0;
/// Interface pixels between the dock and the settings window below it.
const WINDOW_BELOW: f64 = 4.0;

/// The objects of a list in the view; whatever else a newer or an odd host sends there is left out.
fn entries(given: Option<&Json>) -> impl Iterator<Item = &Object> {
    given.and_then(Json::list).unwrap_or_default().iter().filter_map(Json::object)
}

/// Any tone but these three is a warning.
fn tone_of(name: Option<&str>) -> Tone {
    match name {
        Some("bad") => Tone::Bad,
        Some("info") => Tone::Info,
        _ => Tone::Warning,
    }
}

/// Whether Python takes it for true.
fn truthy(value: &Json) -> bool {
    match value {
        Json::Null => false,
        Json::Bool(truth) => *truth,
        Json::Text(text) => !text.is_empty(),
        Json::List(list) => !list.is_empty(),
        Json::Object(object) => !object.is_empty(),
        other => other.number() != Some(0.0),
    }
}

/// What every host sends. The error is Python's.
fn needed<'a>(from: &'a Json, name: &str) -> Result<&'a Json, Mistake> {
    from.get(name).ok_or_else(|| Mistake { kind: "KeyError".to_owned(), text: format!("'{name}'"), at: "Screen::shapes".to_owned() })
}

fn text_of(from: &Json, name: &str) -> Result<String, Mistake> {
    needed(from, name).map(|text| text.text().unwrap_or_default().to_owned())
}

/// Drawn faint where it was placed dimmed, unless the mouse is over it.
fn dimmed_at(shapes: Vec<Shape>, placed: &Placed, ask: &Ask) -> Vec<Shape> {
    if placed.dimmed && !placed.rect.holds((ask.pointer)()) { dimmed(shapes) } else { shapes }
}

/// What a plugin has in the dock: always the same two buttons, whatever it draws now, so that none comes and goes and one without a card can be hidden too.
pub(super) fn chip(of: &InDock) -> Option<DockItem> {
    let ListedPlugin { name, on, shown, .. } = of.plugin;
    let dot = if !of.plugin.problem.is_empty() {
        DockDot::Bad
    } else if !on {
        DockDot::Off
    } else if !shown {
        DockDot::Hidden
    } else if of.folded {
        DockDot::Folded
    } else {
        DockDot::On
    };
    let power = match (of.waits, on) {
        (true, _) => Power::Waiting,
        (false, true) => Power::On,
        (false, false) => Power::Off,
    };
    Some(DockItem::Chip(DockChip {
        name: of.name.clone(),
        drawn: of.name.clone(),
        press: if *on { Action::ShowOrHide(name.clone()) } else { Action::SettingsAt(name.clone()) },
        turn: Action::Window(WindowAction::Start { plugin: name.clone(), on: !on }),
        power,
        dot,
        shown: *shown,
        from_file: of.plugin.from_file,
    }))
}

/// What a drawing goes by.
struct Sight<'a> {
    view: &'a Json,
    sizes: &'a Sizes,
    ask: &'a Ask<'a>,
    now: f64,
}

impl Screen {
    /// What the overlay draws for this view. `notices` are the caller's; an empty text is none. The error is for a view that lacks what every host sends.
    pub fn shapes(&mut self, view: &Json, notices: &[(String, Tone)], ask: &Ask) -> Result<Vec<Shape>, Mistake> {
        self.scale = needed(view, "scale")?.number().unwrap_or(1.0);
        let picture = match view.get("picture").and_then(Json::list) {
            Some([width, height, ..]) => width.number().zip(height.number()).map(|size| (size, format!("{}x{}", width.written(), height.written()))),
            _ => None,
        };
        self.picture = picture.as_ref().map_or(NO_PICTURE, |(size, _)| *size);
        self.see_before_play(view.get("before_play") == Some(&Json::Bool(true))); // an older host does not say
        let now = self.now();
        if self.own.take_over(view) {
            self.save();
        }
        self.own.keep_trying(now);
        self.pace.see(view.get("reading"), now);
        self.pass_on();
        // At the first view, and again when the view says that nobody told it, as after a new start of the host. An older host's view does not say
        if let Some(size) = view.get("text_size")
            && self.said.is_none_or(|said| size.is_null() && now - said >= SAY_AGAIN)
        {
            self.said = Some(now);
            self.say_text_size(self.text_size());
        }
        let known = picture.as_ref().map(|(size, _)| *size);
        self.size = picture.map(|(_, name)| name); // nothing can be moved before the first picture
        self.plugins = needed(view, "plugins")?.list().unwrap_or_default().iter().map(|plugin| self.shown(plugin, view.get("elements").is_some())).collect::<Result<_, _>>()?;
        self.see_answers(now);
        let with_icons = self.around.pixels.is_some();
        self.icons.see(view.get("icons").and_then(Json::object).filter(|_| with_icons).cloned()); // an older host sends none
        if !self.window.open || self.minimized() {
            self.window_at = None;
        }
        let sizes = Sizes::new(self.scale, self.text_size());
        let sight = Sight { view, sizes: &sizes, ask, now };
        self.take_reports(now); // also while hidden, so that reports never pile up
        let notices = self.all_notices(view, notices);
        let counting = self.counting();
        if self.minimized() {
            let waiting = ordered(notices).into_iter().find_map(|notice| match notice.tone {
                Tone::Bad => Some(DockDot::Bad),
                Tone::Warning => Some(DockDot::Warning),
                _ => None,
            });
            return Ok(self.dock_only(&sight, waiting));
        }
        let shown = self.plugins.iter().filter(|plugin| plugin.listed.shown);
        let mut found: Vec<Shape> = shown.flat_map(|plugin| game_shapes(&plugin.drawing.shapes, &sizes, known, ask.measure)).collect();
        found.extend(self.laid_out(&sight, notices, counting.as_deref()));
        if self.window.open {
            found.push(self.dialog(ask.measure)); // last, so that it is drawn above everything else
        }
        Ok(found)
    }

    /// A plugin's part of the view, with what the player chose for it here. `numbered`: the view says its number, as every one since 0.4.0 does.
    fn shown(&self, plugin: &Json, numbered: bool) -> Result<Shown, Mistake> {
        let name = text_of(plugin, "name")?;
        let own = self.own.groups.get(&name);
        let chosen = |group: &str| own.and_then(|own| own.get(group)).copied();
        let group = |group: types::ui::Group| ListedGroup { shown: chosen(&group.name).unwrap_or(group.shown), name: group.name, description: group.description };
        // The parts for web pages are not drawn here, so they are not read at every view
        let drawn = Object::from_iter(["panel", "shapes", "groups"].into_iter().filter_map(|name| Some((name, plugin.get(name)?.clone())))).into();
        Ok(Shown {
            short_title: plugin.get("short_title").and_then(Json::text).map(|short| short.chars().take(SHORT_TITLE).collect()),
            drawing: read(&drawn, &chosen),
            numbers: numbers_of(&drawn, &chosen),
            listed: ListedPlugin {
                title: text_of(plugin, "title")?,
                // A host of 0.4.0 says neither its number nor this, and has no other plugins than LeafPeek's. In every other case what is not said to be LeafPeek's is not
                from_file: plugin.get("from").map_or(numbered, |from| from.text() != Some("leafpeek")),
                on: truthy(needed(plugin, "on")?),
                problem: text_of(plugin, "problem")?,
                shown: self.own.is_shown(&name),
                groups: groups_of(&drawn).into_iter().map(group).collect(),
                name,
            },
        })
    }

    /// Takes in the reports that came since, and drops those whose time is over.
    fn take_reports(&mut self, now: f64) {
        for (text, tone) in std::mem::take(&mut *locked(&self.reports)) {
            self.shown_reports.retain(|report| report.text != text);
            self.shown_reports.push(Report { text, tone, until: now + REPORT_KEPT });
        }
        self.shown_reports.retain(|report| now < report.until);
    }

    /// Each plugin's problem, the host's notices, the caller's, and the screen's own reports with their seconds left.
    fn all_notices(&self, view: &Json, given: &[(String, Tone)]) -> Vec<Notice> {
        let notice = |text: &str, tone| Notice { text: text.to_owned(), tone, left: None };
        let problems = self.plugins.iter().map(|plugin| &plugin.listed).filter(|listed| !listed.problem.is_empty());
        let told = |listed: &ListedPlugin| if listed.from_file { problem_of(&listed.title, &listed.problem) } else { listed.problem.clone() };
        let mut found: Vec<Notice> = problems.map(|listed| notice(&told(listed), Tone::Bad)).collect();
        let text = |given: Option<&Json>| given.and_then(Json::text).filter(|text| !text.is_empty()).map(str::to_owned);
        if view.get("notices").is_some_and(|notices| notices.list().is_some()) {
            found.extend(entries(view.get("notices")).filter_map(|one| Some(notice(&text(one.get("text"))?, tone_of(one.get("tone").and_then(Json::text))))));
        } else if let Some(text) = text(view.get("notice")) {
            found.push(notice(&text, Tone::Warning)); // an older host
        }
        let own = |tone: Tone| if matches!(tone, Tone::Bad | Tone::Info) { tone } else { Tone::Warning };
        found.extend(given.iter().filter(|(text, _)| !text.is_empty()).map(|(text, tone)| notice(text, own(*tone))));
        let now = self.now();
        found.extend(self.shown_reports.iter().map(|report| Notice { left: Some(report.until - now), ..notice(&report.text, report.tone) }));
        found
    }

    fn drag(&self, what: Dragged, at: (f64, f64)) -> Option<Drag> {
        Some(Drag { what, x: at.0, y: at.1, scale: self.scale })
    }

    fn grip(&self) -> DockItem {
        DockItem::Grip { drag: self.drag(Dragged::Dock, (self.dock_at.x, self.dock_at.y)), pace: self.pace.shown() }
    }

    /// The dock's items as they fit into one of `rooms`.
    fn dock_items(&self, sizes: &Sizes, measure: Measure, counting: Option<&str>, rooms: &[f64]) -> Vec<DockItem> {
        let mut items = vec![self.grip()];
        for Shown { listed, short_title, drawing, .. } in &self.plugins {
            let card = !drawing.panel.is_empty();
            items.extend(self.chip_of.unwrap_or(chip)(&InDock {
                plugin: listed,
                name: chip_label(sizes, measure, short_title.as_deref(), &listed.title),
                card,
                folded: card && (self.own.folded.contains(&listed.name) || self.for_room.contains(&listed.name)),
                waits: self.turned.contains_key(&listed.name),
            }));
        }
        if items.len() > 1 {
            items.push(DockItem::Divider);
        }
        items.extend(counting.map(|text| DockItem::Quiet { text: text.to_owned(), action: Action::Capture }));
        let button = |text: &str, action| DockItem::Button { text: text.to_owned(), action, dot: None };
        items.extend([button("Settings", Action::ToggleSettings), button("Hide", Action::ToggleDrawings)]);
        self.fitted(items, sizes, measure, rooms)
    }

    fn fitted(&self, items: Vec<DockItem>, sizes: &Sizes, measure: Measure, rooms: &[f64]) -> Vec<DockItem> {
        if self.chip_of.is_some() { items } else { fit_dock(items, sizes, measure, rooms) }
    }

    /// The width that the dock may have at most, in pixels of the picture.
    fn across(&self, sizes: &Sizes) -> f64 {
        self.picture.0 - sizes.margin
    }

    /// What is to be kept clear, and the minimap's right edge.
    fn areas(&mut self, sight: &Sight) -> (Vec<KeepOut>, Option<f64>) {
        let shown = |name: &str| sight.view.get(name).and_then(finite);
        let (seen, right_now) = (view_areas(sight.view), shown("minimap_right"));
        let (areas, right) = self.layout.steady.update(&seen, right_now, sight.now);
        let minimap = seen.get("minimap").copied();
        let held = self.layout.minimap_picture.update(minimap, right_now, shown("minimap_bottom"), sight.sizes, self.picture, sight.now);
        (keep_out(shown("status_bar"), sight.sizes, self.picture, &areas, right, held), right)
    }

    /// The grip and Show alone.
    fn dock_only(&mut self, sight: &Sight, waiting: Option<DockDot>) -> Vec<Shape> {
        let (keep, minimap_right) = self.areas(sight);
        let show = DockItem::Button { text: "Show".to_owned(), action: Action::ToggleDrawings, dot: waiting };
        let items = |screen: &Self| screen.fitted(vec![screen.grip(), show.clone()], sight.sizes, sight.ask.measure, &[screen.across(sight.sizes)]);
        let size = dock_size(&items(self), sight.sizes, sight.ask.measure);
        let dock_dragged = self.place(TOOLBAR);
        let placed = self.layout.place(&ToPlace {
            picture: self.picture,
            keep: &keep,
            sizes: sight.sizes,
            dock: size,
            dock_dragged,
            minimap_right,
            notices: None,
            cards: &[],
            window: None,
            now: sight.now,
        });
        self.dock_at = placed.dock.rect;
        let Rect { x, y, .. } = placed.dock.rect;
        dimmed_at(dock_shapes(&items(self), sight.sizes, sight.ask.measure, x, y), &placed.dock, sight.ask)
    }

    /// The cards, the notices, the quiet line and the dock.
    fn laid_out(&mut self, sight: &Sight, notices: Vec<Notice>, counting: Option<&str>) -> Vec<Shape> {
        let Sight { sizes, ask, now, .. } = *sight;
        let (keep, minimap_right) = self.areas(sight);
        // Right of the minimap, else across the whole picture; anywhere in it once the player dragged it
        let across = self.across(sizes);
        let beside = if self.place(TOOLBAR).is_some() { across } else { across - dock_x(minimap_right, sizes) };
        let dock = dock_size(&self.dock_items(sizes, ask.measure, counting, &[beside, across]), sizes, ask.measure);
        let block = notice_block(notices, sizes, ask.measure);
        let window = self.window.open.then(|| self.window_rect());
        let kept = RefCell::new(std::mem::take(&mut self.icons));
        let found = {
            let icon = |item| kept.borrow_mut().icon(item, self.around.pixels.as_ref());
            let (on, ahead) = (kept.borrow().on(), |moment| (self.around.ahead)(moment));
            let maker = Cards::new(sizes.clone(), ask.measure, (self.around.time)(), Zone::Ahead(&ahead), on.then_some(&icon));
            let shown = self.plugins.iter().filter(|plugin| plugin.listed.shown && !plugin.drawing.panel.is_empty());
            let card = |Shown { listed, drawing, .. }: &Shown| Card::new(&listed.name, &listed.title, listed.from_file, &drawing.panel, &maker);
            let cards: Vec<(Card, &[usize])> = shown.map(|plugin| (card(plugin), plugin.numbers.as_slice())).collect();
            let boxes: Vec<CardBox> = cards.iter().map(|(card, _)| self.boxed(card, sizes)).collect();
            let placed = self.layout.place(&ToPlace {
                picture: self.picture,
                keep: &keep,
                sizes,
                dock,
                dock_dragged: self.place(TOOLBAR),
                minimap_right,
                notices: block.as_ref().map(|block| (block.width, block.height)),
                cards: &boxes,
                window,
                now,
            });
            drop(boxes);
            self.dock_at = placed.dock.rect;
            self.for_room = placed.cards.iter().filter(|(_, at)| at.folded).map(|(name, _)| name.clone()).collect();
            let (mut found, mut budget, mut in_sight) = (Vec::new(), MOST_BUTTONS, BTreeMap::new());
            for (card, numbers) in &cards {
                let Some(at) = placed.cards.get(&card.name) else { continue };
                let folded = self.own.folded.contains(&card.name) || at.folded;
                let scroll = Some(self.scroll.get(&card.name).copied().unwrap_or(0));
                let how = CardView { cap: at.cap, folded, more_open: at.opened && !folded, scroll };
                let drag = self.drag(Dragged::Card(card.name.clone()), (at.rect.x, at.rect.y));
                let (shapes, used) = card.shapes(&maker, at.rect, &how, budget, drag);
                if !folded {
                    let parts = card.parts_in_sight(sizes, &CardView { more_open: at.opened, ..how });
                    in_sight.insert(card.name.clone(), parts.into_iter().filter_map(|part| numbers.get(part).copied()).collect());
                }
                budget -= used;
                found.extend(dimmed_at(shapes, at, ask));
            }
            (found, placed, in_sight)
        };
        self.icons = kept.into_inner();
        let (mut found, placed, in_sight) = found;
        self.in_sight = in_sight;
        for ids in self.icons.ask(now) {
            self.send("icons", Object::new().with("ids", ids));
        }
        if let (Some(block), Some(at)) = (&block, &placed.notices) {
            found.extend(dimmed_at(notice_shapes(block, sizes, ask.measure, at.rect.x, at.rect.y), at, ask));
        }
        let unread = self.unread_now(sight.view);
        if !unread.is_empty() {
            let line = now_line(&unread, sizes, ask.measure);
            let taken: Vec<Rect> = placed.cards.values().map(|at| at.rect).chain(window).collect();
            let clear = beside_the_minimap(&keep, minimap_right, sizes);
            if let Some(at) = now_place(&line, placed.dock.rect, placed.notices.as_ref().map(|at| at.rect), &clear, &taken, sizes, self.picture) {
                found.extend(dimmed_at(now_shapes(&line, sizes, at.rect.x, at.rect.y), &at, ask));
            }
        }
        // Anew, with the grip where the dock now is and the dots of cards folded for room
        let items = self.dock_items(sizes, ask.measure, counting, &[beside, across]);
        found.extend(dimmed_at(dock_shapes(&items, sizes, ask.measure, placed.dock.rect.x, placed.dock.rect.y), &placed.dock, ask));
        found
    }

    fn boxed<'a>(&self, card: &'a Card, sizes: &'a Sizes) -> CardBox<'a> {
        let folded = self.own.folded.contains(&card.name);
        CardBox {
            name: card.name.clone(),
            width: card.width,
            height: Rc::new(move |cap| card.height(sizes, cap, folded, false)),
            open_height: Rc::new(move |cap| card.height(sizes, cap, folded, true)),
            units: card.units(),
            folded,
            more_open: self.more.contains(&card.name),
            dragged: self.place(&card.name),
            unfold: self.unfold.contains(&card.name),
        }
    }

    /// What does not read now (the view's `now`), in one line: what the player can do something about first. Left out is what a plugin tells itself in
    /// parts of its panel that are drawn here now: not on a folded card, in a hidden group, or behind "N more". Empty where all reads, and from an older
    /// host.
    fn unread_now(&self, view: &Json) -> String {
        let fine = |name: &str| self.plugins.iter().any(|plugin| plugin.listed.name == name && plugin.listed.on && plugin.listed.problem.is_empty());
        let nothing = BTreeSet::new();
        let told = |by: &Object| {
            let (Some(name), Some(each)) = (by.get("plugin").and_then(Json::text), by.get("at").and_then(Json::list)) else { return false };
            let drawn = self.in_sight.get(name).unwrap_or(&nothing);
            let in_sight = |at: &Json| at.whole().and_then(|at| usize::try_from(at).ok()).is_some_and(|at| drawn.contains(&at));
            fine(name) && !each.is_empty() && each.iter().all(|parts| parts.list().is_some_and(|parts| parts.iter().any(in_sight)))
        };
        let unread = entries(view.get("now")).flat_map(|entry| entries(entry.get("unread")));
        let left = unread.filter_map(|one| Some((one, one.get("short")?.text().filter(|short| !short.is_empty())?)));
        let left = left.filter(|(one, _)| !entries(one.get("told_by")).any(told));
        left.min_by_key(|(one, _)| !one.get("do").is_some_and(truthy)).map(|(_, short)| short.to_owned()).unwrap_or_default()
    }

    /// The settings window, where the player left it for this size of the picture, or just below the dock's left end where it opened; always inside the
    /// picture, its top left corner first when the picture is smaller. It stays where it opened while it is open, though the dock grows with the text
    /// size, so that its buttons stay under the mouse.
    fn window_rect(&mut self) -> Rect {
        let s = self.scale;
        let opened = || self.window_at.map(|at| (at.x, at.y));
        let (left, top) = self.place(WINDOW).or_else(opened).unwrap_or((self.dock_at.x, self.dock_at.bottom() + WINDOW_BELOW * s));
        let (width, height) = (settings_window::WIDTH * s, settings_window::height(self.around.capture.is_some()) * s);
        let at = Rect::new(left, top, width, height).inside(self.picture);
        self.window_at = Some(at);
        at
    }

    fn dialog(&mut self, measure: Measure) -> Shape {
        let at = self.window_rect();
        let shut_down = match (self.around.opens.local(), self.sure(self.now())) {
            (true, true) => "Click again to shut down",
            (true, false) => "Shut down",
            (false, true) => "Click again to close",
            (false, false) => "Close overlay",
        };
        let controls = Controls {
            text_size: self.text_size(),
            delay: self.delay(),
            capture: self.around.capture.is_some(),
            page: self.around.opens.page(),
            capture_text: if self.due.is_some() { "Cancel capture" } else { "Capture" }.to_owned(),
            shut_down_text: shut_down.to_owned(),
            notice: self.shown_reports.last().map(|report| report.text.clone()).unwrap_or_default(),
            drag: self.drag(Dragged::SettingsWindow, (at.x, at.y)),
        };
        let plugins: Vec<ListedPlugin> = self.plugins.iter().map(|plugin| plugin.listed.clone()).collect();
        self.window.dialog(at.x, at.y, self.scale, &plugins, &controls, measure).into()
    }
}
