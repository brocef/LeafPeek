//! What every display shows now, as JSON. Follows `Host.view` and what it calls, and the pages of the plugins.

use std::collections::BTreeSet;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use engine::now::Showing;
use engine::reading_status::ReadingStatus;
use engine::view::{Looked, Shown};
use types::ui::check::ELEMENTS;
use types::{Json, Object, Snapshot, ToJson, Value};

use super::{CORE, FONT_SETS, Host, Level, ODD_SURFACES, PART, SURFACES, Seen, as_json, locked, say};
use crate::plugins::{Drawing, Running};
use crate::settings::{self, Setting, Type};

/// The status bar's values and where the character is, in the order of the view.
const VALUES: [&str; 13] = ["level", "exp", "exp_percent", "hp", "hp_max", "mp", "mp_max", "character_name", "character_name_folded", "job", "map", "server", "channel"];
/// Those of them that are decided from several pictures, and so go by looks alone.
const OF_LOOKS: [&str; 2] = ["server", "channel"];

/// What the overlay of `leafpeek run` never reads of a view that has `earlier`, which this host always sends: of the view itself, and of each plugin's entry.
/// `view_to_draw` leaves these out. Whatever the overlay reads one day has to go from here; `rust/dev/tests/pace.rs` and the book `host-loop.jsonl` check it.
pub const NOT_DRAWN: [&str; 6] = ["settings", "values", "not_needed", "silent", "declarations", "unsaved"];
pub const NOT_DRAWN_OF_A_PLUGIN: [&str; 7] = ["started", "settings", "own_page", "web_panel", "overview", "data", "explains"];

/// The HTML that shows a plugin.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Page {
    /// The plugin's own file.
    Own(PathBuf),
    /// The one for every plugin: `leafpeek/host/web/panel.html`.
    Panel,
}

fn object(settings: &[(String, settings::Value)]) -> Object {
    settings.iter().map(|(name, value)| (name.as_str(), as_json(value))).collect()
}

/// A setting's declaration as a display reads it, so that it can build a form. Follows `leafpeek.host.settings.declaration`.
fn declaration(owner: &str, setting: &Setting) -> Json {
    let kind = match setting.kind {
        Type::Boolean => "boolean",
        Type::Integer => "integer",
        Type::Number => "number",
        Type::Text => "text",
    };
    let limit = |value: &Option<settings::Value>| value.as_ref().map(as_json);
    let found = Object::new().with("name", setting.name.as_str()).with("type", kind).with("default", as_json(&setting.default));
    let found = found.with("description", setting.description.as_str()).with("minimum", limit(&setting.minimum)).with("maximum", limit(&setting.maximum));
    let mut found = found.with("restart", setting.restart);
    if owner == CORE && setting.name == "font_set" {
        found.set("choices", FONT_SETS.to_vec());
    }
    if let Some(none) = &setting.no_limit {
        found.set("no_limit", as_json(none)); // a display offers it only where it is said
    }
    found.into()
}

/// Each value with how many whole seconds ago it was last accepted, or None when it was accepted from the newest picture. One that was not read
/// since this character's play began is left out.
fn status_bar_values(look: &Shown, showing: &Showing, now: f64) -> Object {
    let of = |name: &str| -> (Option<f64>, &Snapshot) { if OF_LOOKS.contains(&name) { (look.picture_time, &look.values) } else { (showing.picture_time, &showing.values) } };
    let mut found = Object::new();
    for (name, newest, accepted) in VALUES.into_iter().filter_map(|name| of(name).1.get(name).map(|accepted| (name, of(name).0, accepted))) {
        let current = newest.is_some_and(|newest| accepted.read_at >= newest);
        let value = match &accepted.value {
            Some(Value::Map(map)) => map.name.to_json(),
            Some(Value::MapTitle(title)) => title.name.to_json(), // several maps share it
            other => other.to_json(),
        };
        let age = (!current).then(|| ((now - accepted.read_at) as i64).max(0));
        found.set(name, Object::new().with("value", value).with("age", age));
    }
    found
}

/// Where the minimap ends, in pixels of the picture: where its area begins and the reader's edge times the area's scale.
fn minimap_edge(shown: &Shown, name: &str, start: impl Fn(&types::ReadArea) -> i64) -> Json {
    let (Some(area), Some(edge)) = (shown.looked.area("minimap"), shown.values.get(name).and_then(|edge| edge.value.as_ref())) else { return Json::Null };
    match edge {
        Value::Whole(edge) => (start(area) + edge * area.scale).into(),
        Value::Fraction(edge) => (start(area) as f64 + edge * area.scale as f64).into(),
        _ => Json::Null,
    }
}

impl Host {
    /// What every display shows now. Places are in pixels of the picture. The values, the pictures a second and the shapes that follow something go by every
    /// picture. All else goes by looks: the places of the panels too, by which the dock and the cards stand.
    pub fn view(&self) -> Object {
        self.view_with(true)
    }

    /// The same without what the overlay of this program does not read (`NOT_DRAWN`). It is made anew at each look of the overlay, so nothing in it grows old, and
    /// what is left out took most of the time, among it a question to the disk for each plugin.
    pub fn view_to_draw(&self) -> Object {
        self.view_with(false)
    }

    fn view_with(&self, whole: bool) -> Object {
        let wants = |name: &str| whole || !NOT_DRAWN.contains(&name);
        let now = (self.clock)(); // before the values: in the other order, one just read would look old
        let Seen { look: shown, showing, .. } = self.seen();
        let looked = &shown.looked;
        let (notices, scale, text_size, not_needed) = {
            let moving = locked(&self.moving);
            let mut notices: Vec<(String, &str)> = Vec::new();
            if !moving.notice.is_empty() {
                notices.push((self.for_player(&moving.notice), "warning"));
            }
            for told in moving.told.iter().filter(|told| now < told.until) {
                notices.push((self.for_player(&told.text), if told.level <= Level::Info { "info" } else { "warning" }));
            }
            (notices, moving.scale, moving.text_size, moving.not_needed.clone().unwrap_or_default())
        };
        // Each drawing once, so that `icons` is about the drawings given
        let all = self.plugins.all();
        let plugins: Vec<(&Arc<Running>, Arc<Drawing>)> = all.iter().map(|plugin| (plugin, plugin.drawing())).collect();
        let area = |name| looked.area(name);
        let mut view = Object::new();
        view.set("elements", ELEMENTS); // which parts, shapes, fields and words may be in it
        view.set("picture", looked.picture.to_json());
        view.set("scale", scale);
        view.set("status_bar", area("exp_text").map(|area| area.y));
        view.set("areas", Json::Object(looked.areas.iter().map(|(name, area)| (*name, vec![area.x, area.y, area.width, area.height].into())).collect()));
        view.set("minimap_right", minimap_edge(&shown, "minimap_edge", |area| area.x));
        view.set("minimap_bottom", minimap_edge(&shown, "minimap_bottom", |area| area.y));
        view.set("notices", notices.iter().map(|(text, tone)| Object::new().with("text", text.as_str()).with("tone", *tone).into()).collect::<Json>());
        view.set("notice", notices.iter().map(|(text, _)| text.as_str()).collect::<Vec<_>>().join("   "));
        if wants("settings") {
            view.set("settings", object(&self.values(CORE)));
        }
        if wants("values") {
            view.set("values", status_bar_values(&shown, &showing, now));
        }
        let reads = showing.reading.is_reading();
        let (reason, per_second) = match showing.reading {
            ReadingStatus::Waiting => (None, None),
            ReadingStatus::Reading { per_second } => (None, per_second),
            ReadingStatus::NoPicture { reason } => (Some(reason.word()), None),
        };
        let status = Object::new().with("state", showing.reading.state()).with("reason", reason).with("per_second", per_second);
        view.set("reading", status.with("missed", reads && self.saying.missed()));
        let telling: Vec<(&str, &Drawing)> = plugins
            .iter()
            .filter(|(plugin, _)| reads && plugin.on() && plugin.shown_problem().is_empty())
            .map(|(plugin, drawing)| (plugin.manifest().name.as_str(), drawing.as_ref()))
            .collect();
        view.set("now", if reads { self.saying.entries(&telling) } else { Json::List(Vec::new()) });
        if wants("not_needed") {
            view.set("not_needed", not_needed);
        }
        if wants("silent") {
            view.set("silent", self.plugins.silent());
        }
        if wants("declarations") {
            view.set(
                "declarations",
                Json::Object(self.declared().iter().map(|own| (own.owner.as_str(), own.settings.iter().map(|one| declaration(&own.owner, one)).collect())).collect()),
            );
        }
        view.set("plugins", plugins.iter().map(|(plugin, drawing)| self.plugin_view(plugin, drawing, whole)).collect::<Json>());
        let items: BTreeSet<i64> = plugins.iter().flat_map(|(_, drawing)| drawing.items.iter().copied()).collect();
        let icons = self.icons.as_ref().and_then(|icons| icons.versions(&items));
        view.set("icons", icons.map(|icons| Json::Object(icons.into_iter().map(|(id, version)| (id.to_string(), version.into())).collect())));
        view.set("text_size", text_size);
        let (earlier, unsaved) = self.kept();
        view.set("earlier", earlier);
        view.set("share", self.share(looked));
        view.set("before_play", looked.before_play);
        if wants("unsaved") {
            view.set("unsaved", unsaved);
        }
        view
    }

    /// What the player chose before the overlay kept its own settings, and the settings that could not be written, by owner. Owners without any are
    /// left out.
    fn kept(&self) -> (Object, Object) {
        let owned = locked(&self.owned);
        let (mut earlier, mut unsaved) = (Object::new(), Object::new());
        for (owner, found) in self.declared().iter().filter_map(|own| Some((own.owner.as_str(), owned.get(&own.owner)?))) {
            if !found.earlier.is_empty() {
                earlier.set(owner, found.earlier.clone());
            }
            if !found.unsaved.is_empty() {
                unsaved.set(owner, found.unsaved.clone());
            }
        }
        (earlier, unsaved)
    }

    /// What kind of share the picture that was read comes from, or None when pictures come from no browser. What a page said of it is logged, once for
    /// each kind that no display knows.
    fn share(&self, looked: &Looked) -> Option<Object> {
        if !self.browser {
            return None;
        }
        let surface = |known: &str| Some(Object::new().with("surface", known));
        let said = looked.surface.as_deref();
        if let Some(known) = said.filter(|said| SURFACES.contains(said)) {
            return surface(known);
        }
        // "unknown" is the share kit's word for a browser that did not say
        let odd: Option<String> = said.filter(|said| *said != "unknown").map(|said| said.chars().take(40).collect());
        // Before any picture, nobody can have said anything
        let new = looked.picture.is_some() && {
            let known = &mut locked(&self.moving).odd_surfaces;
            known.len() < ODD_SURFACES && known.insert(odd.clone())
        };
        if new {
            let text = match odd {
                None => "the browser did not say whether it shares a window".to_owned(),
                Some(odd) => format!("the browser shares something that LeafPeek does not know: {}", python::json::repr_text(&odd)),
            };
            self.say(Level::Info, text);
        }
        surface("unknown")
    }

    /// One plugin's entry. `started` and `settings` come from the same values, so they always agree.
    fn plugin_view(&self, plugin: &Running, drawing: &Drawing, whole: bool) -> Json {
        let wants = |name: &str| whole || !NOT_DRAWN_OF_A_PLUGIN.contains(&name);
        let manifest = plugin.manifest();
        let groups = manifest.groups.iter().map(|group| {
            let found = Object::new().with("name", group.name.as_str()).with("description", group.description.as_str()).with("shown", group.shown);
            Json::Object(found)
        });
        let (title, short_title) = plugin.titles();
        let mut found = Object::new().with("name", manifest.name.as_str()).with("title", title);
        found.set("short_title", short_title);
        found.set("from", if manifest.own { "leafpeek" } else { "file" });
        found.set("on", plugin.on());
        found.set("problem", self.for_player(&plugin.shown_problem()));
        let again = plugin.started_again();
        // Only in a view that is not for drawing. It is not in the list above, since most entries have none
        if again > 0 && whole {
            found.set("started_again", i64::from(again));
        }
        if whole && plugin.no_room() {
            found.set("no_room", true);
        }
        if whole && plugin.no_room_for_records() {
            found.set("no_room_for_records", true);
        }
        if let Some(gave_up) = plugin.gave_up().filter(|_| whole) {
            found.set("not_kept", Object::new().with("since", gave_up.since.map(|moment| moment / 1000.0)));
        }
        if whole && plugin.still_starting() {
            found.set("starting", true);
        }
        // No other host's view ever has the word
        if whole && manifest.without_game() && self.is_looking() {
            found.set("without_game", true);
        }
        if let Some(takes) = plugin.takes().filter(|_| whole) {
            found.set("takes", i64::from(takes));
        }
        if wants("started") || wants("settings") {
            let values = self.values(&manifest.name);
            found.set("started", values.iter().find(|(name, _)| name == settings::ADDED).map(|(_, value)| as_json(value)));
            found.set("settings", object(&values));
        }
        if wants("own_page") {
            found.set("own_page", matches!(self.page(&manifest.name), Some(Ok(Page::Own(_)))));
        }
        found.set("groups", groups.collect::<Json>());
        let drawing = {
            // Locked once for the drawing, so that all its shapes are of one picture. It knows the look of every drawing, since the plugins got that after it
            let followed = locked(&self.following);
            drawing.in_place(|follows| followed.following.place(follows), wants)
        };
        if let Json::Object(drawing) = drawing {
            found.update(drawing);
        }
        found.into()
    }

    /// The PNG file of an item's icon that the view's `icons` named with this version. It only looks in memory: asking for a file never starts a
    /// download, since any web site open in the player's browser could ask.
    pub fn icon(&self, id: i64, version: &str) -> Option<Arc<[u8]>> {
        self.icons.as_ref()?.png(id, version)
    }

    /// The HTML that shows a plugin; None for a name that is none. When it cannot be found out whether the plugin has its own (its folder `web` cannot
    /// be opened, say), the operator is told, and the error is for the caller to answer.
    pub fn page(&self, plugin: &str) -> Option<io::Result<Page>> {
        let own = self.plugin(plugin)?.manifest().folder.join("web").join("index.html");
        Some(match self.shelf.files.about(&own) {
            Ok(_) => Ok(Page::Own(own)),
            Err(error) if matches!(files::meant(&error), io::ErrorKind::NotFound | io::ErrorKind::NotADirectory) => Ok(Page::Panel),
            Err(error) => {
                self.unread(plugin, &error, &own, None);
                Err(error)
            }
        })
    }

    /// Tells the operator why a plugin's page could not be read, once until the reason changes, since every display asks again.
    pub fn page_unread(&self, plugin: &str, error: &io::Error, page: &Path) {
        self.unread(plugin, error, page, Some(page));
    }

    fn unread(&self, plugin: &str, error: &io::Error, path: &Path, found: Option<&Path>) {
        let why = format!("{}: {}", files::kind(error), files::said(error, path));
        let before = locked(&self.moving).unread.insert(plugin.to_owned(), why.clone());
        if before.as_ref() == Some(&why) {
            return;
        }
        let found = found.map(|page| format!(", {},", page.display())).unwrap_or_default();
        say(&self.log, Level::Warning, PART, format!("the page of the plugin {plugin}{found} cannot be read: {why}"));
    }

    /// The page was read, so the next failure is told again. Finding it is not enough: a page can be found and still not be readable.
    pub fn page_read(&self, plugin: &str) {
        locked(&self.moving).unread.remove(plugin);
    }
}
