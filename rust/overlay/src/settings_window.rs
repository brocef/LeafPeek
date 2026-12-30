//! The settings window on the overlay: its layout and its own state (open or closed, the chosen plugin, the first row shown). Follows
//! `leafpeek/host/settings_window.py`.
//!
//! From top to bottom: the plugins, with what is the chosen plugin's own; "On this overlay", which is kept in `overlay.json` alone; and "LeafPeek", which
//! is the core's.
//!
//! It decides only where things are and what they say. Every size is in pixels of the game's interface, multiplied by the view's scale and never by the
//! text size, so that a button stays under the mouse while the text size changes. Its height never changes while LeafPeek runs.

use system::{Action, Button, Colour, Dialog, Drag, Line, Shape, Target, Text, WindowAction};

use crate::Measure;
use crate::sign::{self, LOADED, problem_of};
use crate::sizes::{self, Font, width};

/// Sizes in pixels of the interface; `PAD` is inside each row, from its left edge.
pub const WIDTH: f64 = 300.0;
const ROW: f64 = 20.0;
/// The letters' size.
const LETTERS: f64 = 11.0;
const PAD: f64 = 4.0;
const SEPARATOR: f64 = 8.0;
/// A letter's width, compared with its size, where this window counts letters. The rows of the list are measured, since a plugin chooses its title.
const LETTER: f64 = 0.62;
const LIST_ROWS: usize = 5;
const PROBLEM_ROWS: usize = 3;
const NOTICE_ROWS: usize = 3;
/// Of the switches of a plugin's groups.
const COLUMNS: usize = 2;
/// The most groups that a plugin can have (`leafpeek/host/settings.py`).
const MOST_GROUPS: usize = 8;
const GROUP_ROWS: usize = MOST_GROUPS / COLUMNS;
/// Letters in a row of text.
const FITS: usize = ((WIDTH - 2.0 * PAD) / (LETTER * LETTERS)) as usize;
const RED: Colour = Colour::new(0xff, 0x50, 0x50);
const LABEL: Colour = Colour::new(0xc0, 0xd0, 0xe0);
const BORDER: Colour = Colour::new(0xa0, 0xb0, 0xc0);
/// The room that a row keeps for what is wrong with a plugin from a file, and the least that is left for it, in usual letters.
const LEAST_STATE: f64 = 12.0;
const FEWEST: f64 = 4.0;
/// Between a row's title and what it says at its right, in usual letters.
const BETWEEN: f64 = 2.0;
const SHOW_MEANS: &str = "Whether this overlay draws the plugin. It goes on working while it is hidden.";

/// A plugin as the window lists it.
#[derive(Debug, Clone, PartialEq)]
pub struct ListedPlugin {
    pub name: String,
    pub title: String,
    /// It did not come with LeafPeek.
    pub from_file: bool,
    pub on: bool,
    /// Empty when nothing is wrong.
    pub problem: String,
    /// Whether this overlay draws it.
    pub shown: bool,
    pub groups: Vec<ListedGroup>,
}

/// A group of a plugin's drawings, which the player can hide.
#[derive(Debug, Clone, PartialEq)]
pub struct ListedGroup {
    pub name: String,
    pub description: String,
    pub shown: bool,
}

/// What the window shows that is not its own.
#[derive(Debug, Clone, PartialEq)]
pub struct Controls {
    pub text_size: f64,
    /// Before a capture, in seconds.
    pub delay: i64,
    /// Whether Capture and View screenshots are drawn.
    pub capture: bool,
    /// Whether Open web UI is.
    pub page: bool,
    pub capture_text: String,
    pub shut_down_text: String,
    pub notice: String,
    /// For the title bar.
    pub drag: Option<Drag>,
}

/// The window's height in pixels of the interface: the title bar, "Plugins", the list, the problem, two rows of the plugin's buttons, a separator, "On this
/// overlay", Show on game, the groups, the text size, Capture (only with pictures at hand), a separator, "LeafPeek", two rows of buttons and the notice.
pub fn height(capture: bool) -> f64 {
    let rows = (1 + 1 + LIST_ROWS + PROBLEM_ROWS + 2) + (1 + 1 + GROUP_ROWS + 1 + usize::from(capture)) + (1 + 2 + NOTICE_ROWS);
    rows as f64 * ROW + 2.0 * SEPARATOR
}

/// The text, or its start ending in "…" when it has more letters.
fn cut(text: &str, letters: i64) -> String {
    let letters = usize::try_from(letters).unwrap_or(0);
    if python::count(text) <= letters { text.to_string() } else { python::start(text, letters.saturating_sub(1)).to_string() + "…" }
}

/// The text in rows by words, at most so many, the last ending in "…" when some is left out.
fn wrap(text: &str, rows: usize) -> Vec<String> {
    let mut lines = wrapped(text, FITS);
    if lines.len() > rows {
        lines.truncate(rows);
        if let Some(last) = lines.last_mut() {
            *last = python::start(last, FITS - 1).to_string() + "…";
        }
    }
    lines
}

/// As Python's `textwrap.wrap` for a text whose words have one space between them: a word longer than a line is broken where the line ends.
fn wrapped(text: &str, letters: usize) -> Vec<String> {
    let mut pieces: Vec<String> = Vec::new();
    for word in python::words(text) {
        if !pieces.is_empty() {
            pieces.push(" ".to_string());
        }
        pieces.push(word.to_string());
    }
    let mut lines: Vec<String> = Vec::new();
    let mut pieces = pieces.into_iter().peekable();
    while pieces.peek().is_some() {
        if !lines.is_empty() {
            pieces.next_if(|piece| piece == " ");
        }
        let (mut line, mut used): (Vec<String>, usize) = (Vec::new(), 0);
        while let Some(piece) = pieces.next_if(|piece| used + python::count(piece) <= letters) {
            used += python::count(&piece);
            line.push(piece);
        }
        if let Some(word) = pieces.peek_mut().filter(|word| used < letters && python::count(word) > letters) {
            let (start, rest) = python::split_at(word, letters - used);
            line.push(start.to_string());
            *word = rest.to_string();
        }
        line.pop_if(|last| last.trim().is_empty());
        if !line.is_empty() {
            lines.push(line.concat());
        }
    }
    lines
}

/// What a plugin's row says at its right, in at most this width.
fn state(plugin: &ListedPlugin, measure: Measure, font: &Font, most: f64) -> String {
    match (plugin.on, plugin.shown, plugin.problem.as_str()) {
        (true, true, _) => "on".to_string(),
        (true, false, _) => "on, hidden".to_string(),
        (false, _, "") => "off".to_string(),
        (false, _, problem) => sizes::cut(measure, &format!("off: {problem}"), font, most),
    }
}

/// A group's name as the player reads it: `recent_events` as "Recent events". Names are plain small letters, digits and `_`.
fn named(group: &str) -> String {
    let words = group.replace('_', " ").to_lowercase();
    let mut letters = words.chars();
    letters.next().map(|first| first.to_uppercase().chain(letters).collect()).unwrap_or_default()
}

/// A button's width, for the longest text that it can have, so that it never changes its size between two clicks.
fn wide(texts: &[&str]) -> f64 {
    12.0 + 7.0 * texts.iter().map(|text| python::count(text)).max().unwrap_or(0) as f64
}

/// The window's own state.
#[derive(Debug, Clone, Default)]
pub struct SettingsWindow {
    pub open: bool,
    /// The chosen plugin's name; the first is chosen while there is none.
    pub chosen: Option<String>,
    /// The first plugin that the list shows.
    pub first: usize,
    /// How many plugins there were at the last drawing, for scrolling.
    count: usize,
    /// The list goes to the chosen plugin at the next drawing.
    show_chosen: bool,
    /// The switch that was pressed last: what it means is shown.
    pressed: Option<Switch>,
}

#[derive(Debug, Clone, PartialEq)]
enum Switch {
    ShowOnGame,
    Group(String),
}

impl SettingsWindow {
    pub fn toggle(&mut self) {
        let open = !self.open;
        if open {
            (self.chosen, self.first, self.pressed) = (None, 0, None);
        }
        self.open = open;
    }

    pub fn close(&mut self) {
        self.open = false;
    }

    fn choose(&mut self, name: &str) {
        (self.chosen, self.pressed) = (Some(name.to_string()), None);
    }

    /// Opens the window, or keeps it open, with this plugin chosen and in the list's view: for the dock's name of a plugin that is off.
    pub fn open_at(&mut self, name: &str) {
        if !self.open {
            self.toggle();
        }
        self.choose(name);
        self.show_chosen = true;
    }

    /// By rows, never past either end.
    fn scroll(&mut self, by: i64) {
        let first = i64::try_from(self.first).unwrap_or(0).saturating_add(by).max(0);
        self.first = usize::try_from(first).unwrap_or(0).min(self.count.saturating_sub(LIST_ROWS));
    }

    /// Does what a button of the window changes in the window itself. Everything else that it asks for is the host's to do, also for a switch.
    pub fn act(&mut self, action: &WindowAction) {
        match action {
            WindowAction::Close => self.close(),
            WindowAction::Choose(name) => self.choose(name),
            WindowAction::ScrollList(by) => self.scroll(*by),
            WindowAction::Show { group, .. } => self.pressed = Some(group.clone().map_or(Switch::ShowOnGame, Switch::Group)),
            _ => {}
        }
    }

    /// The group whose switch was pressed last, "" for Show on game.
    pub fn pressed(&self) -> Option<&str> {
        self.pressed.as_ref().map(|switch| match switch {
            Switch::ShowOnGame => "",
            Switch::Group(name) => name.as_str(),
        })
    }

    /// The window with its top left corner at (left, top) in pixels of the picture.
    pub fn dialog(&mut self, left: f64, top: f64, scale: f64, plugins: &[ListedPlugin], controls: &Controls, measure: Measure) -> Dialog {
        self.count = plugins.len();
        let last_first = plugins.len().saturating_sub(LIST_ROWS);
        self.first = self.first.min(last_first);
        let at = self.chosen.as_ref().and_then(|chosen| plugins.iter().position(|plugin| plugin.name == *chosen));
        match at {
            None => self.chosen = plugins.first().map(|plugin| plugin.name.clone()),
            Some(at) if self.show_chosen && !(self.first..self.first + LIST_ROWS).contains(&at) => self.first = at.min(last_first),
            Some(_) => {}
        }
        self.show_chosen = false;
        let chosen = plugins.get(at.unwrap_or(0));
        let mut sheet = Sheet { left, top, s: scale, shapes: Vec::new() };
        let s = scale;
        let title = Button { size: LETTERS * s, drag: controls.drag.clone(), ..Button::new(left, top, (WIDTH - ROW) * s, ROW * s, "LeafPeek settings", Action::Nothing) };
        sheet.shapes.push(title.into());
        let close = Button { size: LETTERS * s, ..Button::new(left + (WIDTH - ROW) * s, top, ROW * s, ROW * s, "✕", Action::Window(WindowAction::Close)) };
        sheet.shapes.push(close.into());
        self.draw_list(&mut sheet, plugins, chosen, measure);
        let mut row = (2 + LIST_ROWS + PROBLEM_ROWS + 2) as f64 + SEPARATOR / ROW;
        if let Some(chosen) = chosen {
            self.draw_chosen(&mut sheet, chosen, row);
        }
        sheet.line(row);
        sheet.text(row, "On this overlay", LABEL, PAD);
        sheet.at_right(row, "Hide all drawings", WindowAction::HideAll);
        row += (2 + GROUP_ROWS) as f64;
        sheet.text(row, "Text size", Colour::WHITE, PAD);
        sheet.button(row, 84.0, 24.0, "−", Action::Window(WindowAction::Resize(1.0 / 1.15)), "");
        sheet.text(row, &format!("{}%", (controls.text_size * 100.0).round_ties_even()), Colour::WHITE, 114.0);
        sheet.button(row, 154.0, 24.0, "+", Action::Window(WindowAction::Resize(1.15)), "");
        row += 1.0;
        if controls.capture {
            sheet.buttons(
                row,
                [
                    (controls.capture_text.as_str(), Action::Capture, wide(&["Capture", "Cancel capture"])),
                    ("▾", Action::Window(WindowAction::SetDelay(Some(-1))), wide(&["▾"])),
                    (&format!("{} s", controls.delay), Action::Window(WindowAction::SetDelay(None)), wide(&["30 s"])),
                    ("▴", Action::Window(WindowAction::SetDelay(Some(1))), wide(&["▴"])),
                ],
            );
            row += 1.0;
        }
        row += SEPARATOR / ROW;
        sheet.line(row);
        sheet.text(row, "LeafPeek", LABEL, PAD);
        if controls.page {
            sheet.at_right(row, "Open web UI", open(Target::Page, "core"));
        }
        row += 1.0;
        let opens = |text, what| (text, Action::Window(open(what, "core")), wide(&[text]));
        let screenshots = controls.capture.then(|| opens("View screenshots", Target::Screenshots));
        sheet.buttons(row, screenshots.into_iter().chain([opens("Configure", Target::Configure), opens("Open logs", Target::Logs)]));
        let shut_down = controls.shut_down_text.as_str();
        let shut_down = (shut_down, Action::Window(WindowAction::ShutDown), wide(&[shut_down, "Click again to shut down", "Close overlay"]));
        sheet.buttons(row + 1.0, [opens("Report issue", Target::Report), shut_down]);
        for (number, words) in wrap(&controls.notice, NOTICE_ROWS).iter().enumerate() {
            sheet.text(row + 2.0 + number as f64, words, RED, PAD);
        }
        Dialog::new(left, top, WIDTH * s, height(controls.capture) * s, sheet.shapes)
    }

    fn draw_list(&self, sheet: &mut Sheet, plugins: &[ListedPlugin], chosen: Option<&ListedPlugin>, measure: Measure) {
        sheet.text(1.0, "Plugins", LABEL, PAD);
        let scrolling = plugins.len() > LIST_ROWS;
        let row_width = WIDTH - 2.0 * PAD - if scrolling { ROW } else { 0.0 };
        // As a canvas draws a button that has no shapes of its own
        let plain = Button::new(0.0, 0.0, 0.0, 0.0, "", Action::Nothing);
        let font = Font { size: LETTERS * sheet.s, line: ROW * sheet.s, face: plain.face, weight: plain.weight };
        let (letter, inner) = (LETTER * font.size, (row_width - 2.0 * PAD) * sheet.s);
        if plugins.is_empty() {
            sheet.text(2.0, "No plugins are running.", Colour::WHITE, PAD);
        }
        for (number, plugin) in plugins.iter().skip(self.first).take(LIST_ROWS).enumerate() {
            let is_chosen = chosen.is_some_and(|chosen| std::ptr::eq(chosen, plugin));
            let mark = if is_chosen { "▸ " } else { "" };
            let mut title = format!("{mark}{}", sign::named(&plugin.title, plugin.from_file));
            if plugin.from_file {
                // So that a long title never runs into what the row says at its right
                let kept = width(measure, &state(plugin, measure, &font, LEAST_STATE * letter), &font);
                title = sizes::cut(measure, &title, &font, inner - BETWEEN * letter - kept);
            }
            let room = f64::max(inner - width(measure, &title, &font) - BETWEEN * letter, FEWEST * letter);
            let choose = Action::Window(WindowAction::Choose(plugin.name.clone()));
            sheet.button((2 + number) as f64, PAD, row_width, &title, choose, &state(plugin, measure, &font, room));
        }
        if scrolling {
            let x = WIDTH - PAD - ROW + 2.0;
            sheet.button(2.0, x, ROW - 2.0, "▴", Action::Window(WindowAction::ScrollList(-1)), "");
            sheet.button((1 + LIST_ROWS) as f64, x, ROW - 2.0, "▾", Action::Window(WindowAction::ScrollList(1)), "");
        }
    }

    /// What is the chosen plugin's own; its switches begin a row below `row`.
    fn draw_chosen(&self, sheet: &mut Sheet, chosen: &ListedPlugin, row: f64) {
        let problem_row = 2 + LIST_ROWS;
        let groups = chosen.groups.iter().take(MOST_GROUPS);
        let words = if !chosen.problem.is_empty() && chosen.from_file {
            problem_of(&chosen.title, &chosen.problem)
        } else if !chosen.problem.is_empty() {
            format!("{}: {}", chosen.title, chosen.problem)
        } else {
            match &self.pressed {
                Some(Switch::ShowOnGame) => SHOW_MEANS.to_string(),
                Some(Switch::Group(name)) => groups.clone().find(|group| group.name == *name).map(|group| group.description.clone()).unwrap_or_default(),
                None => String::new(),
            }
        };
        for (number, words) in wrap(&words, PROBLEM_ROWS).iter().enumerate() {
            sheet.text((problem_row + number) as f64, words, if chosen.problem.is_empty() { LABEL } else { RED }, PAD);
        }
        let name = &chosen.name;
        let opens = |text, what| (text, Action::Window(open(what, name)), wide(&[text]));
        let start = Action::Window(WindowAction::Start { plugin: name.clone(), on: !chosen.on });
        let start = (if chosen.on { "Stop" } else { "Start" }, start, wide(&["Start", "Stop"]));
        sheet.buttons((problem_row + PROBLEM_ROWS) as f64, [opens("Configure", Target::Configure), start]);
        // LeafPeek's issues page is no help with somebody else's plugin, so the words stand in the button's place
        let logs = opens("Open logs", Target::Logs);
        let (last_row, beside) = ((problem_row + PROBLEM_ROWS + 1) as f64, PAD + logs.2 + 4.0 + PAD);
        let report = (!chosen.from_file).then(|| opens("Report issue", Target::Report));
        sheet.buttons(last_row, [logs].into_iter().chain(report));
        if chosen.from_file {
            sheet.text(last_row, LOADED, LABEL, beside);
        }
        let wide = (WIDTH - 2.0 * PAD - 4.0 * (COLUMNS - 1) as f64) / COLUMNS as f64;
        let letters = ((wide - 2.0 * PAD) / (LETTER * LETTERS)) as i64 - 3 - 1; // beside "off" and a space
        let mut switch = |row: f64, column: usize, group: Option<&String>, words: &str, on: bool| {
            let press = WindowAction::Show { plugin: name.clone(), group: group.cloned(), shown: !on };
            sheet.button(row, PAD + column as f64 * (wide + 4.0), wide, &cut(words, letters), Action::Window(press), if on { "on" } else { "off" });
        };
        switch(row + 1.0, 0, None, "Show on game", chosen.shown);
        for (number, group) in groups.enumerate() {
            switch(row + 2.0 + (number / COLUMNS) as f64, number % COLUMNS, Some(&group.name), &named(&group.name), group.shown);
        }
    }
}

fn open(what: Target, owner: &str) -> WindowAction {
    WindowAction::Open { what, owner: owner.to_string() }
}

/// The window's shapes as they are laid down, row by row.
struct Sheet {
    left: f64,
    top: f64,
    s: f64,
    shapes: Vec<Shape>,
}

impl Sheet {
    fn y(&self, row: f64) -> f64 {
        self.top + row * ROW * self.s
    }

    fn text(&mut self, row: f64, words: &str, colour: Colour, x: f64) {
        let s = self.s;
        self.shapes.push(Text { colour, size: LETTERS * s, ..Text::new(self.left + x * s, self.y(row) + (ROW - LETTERS) / 2.0 * s - s, words) }.into());
    }

    fn button(&mut self, row: f64, x: f64, width: f64, words: &str, action: Action, detail: &str) {
        let s = self.s;
        let button = Button::new(self.left + x * s, self.y(row) + s, width * s, (ROW - 2.0) * s, words, action);
        self.shapes.push(Button { size: LETTERS * s, detail: detail.to_string(), ..button }.into());
    }

    /// Buttons beside each other, each with its text, what it does and its width.
    fn buttons<'a>(&mut self, row: f64, given: impl IntoIterator<Item = (&'a str, Action, f64)>) {
        let mut x = PAD;
        for (words, action, width) in given {
            self.button(row, x, width, words, action, "");
            x += width + 4.0;
        }
    }

    /// A separator above this row.
    fn line(&mut self, row: f64) {
        let (s, y) = (self.s, self.y(row) - SEPARATOR / 2.0 * self.s);
        self.shapes.push(Line { colour: BORDER, ..Line::new(self.left + PAD * s, y, self.left + (WIDTH - PAD) * s, y) }.into());
    }

    /// A button in a line that is otherwise free, so that no other button has another place without it.
    fn at_right(&mut self, row: f64, words: &str, action: WindowAction) {
        let width = wide(&[words]);
        self.button(row, WIDTH - PAD - width, width, words, Action::Window(action), "");
    }
}
