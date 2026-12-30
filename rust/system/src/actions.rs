//! What the overlay's buttons do, as plain descriptions. The canvas hands a description back when its button is clicked or dragged, or the wheel is
//! turned over a card, and the host then does it. In Python a button carries a function; a description can be compared, copied and written into a book.
//!
//! `leafpeek/host/screen.py` holds the functions that these stand for. Cards and plugins are named by the plugin's name.

/// What a click does.
#[derive(Debug, Clone, PartialEq)]
pub enum Action {
    Nothing,
    /// What an element that a plugin drew does.
    FromPlugin(FromPlugin),
    /// Folds a card to its title bar, or unfolds it.
    Fold(String),
    /// A card's "N more" and "Fewer".
    MoreOrFewer(String),
    /// Up and Down at a card's foot: moves it by so many lines, not below 0 nor past `most`, the last position of the drawing it came from.
    Scroll {
        card: String,
        lines: i64,
        most: usize,
    },
    /// A plugin's name in the dock: whether this overlay draws the plugin, as Show on game in the settings window.
    ShowOrHide(String),
    /// The same of a plugin that is off, which has nothing to hide: the settings window, open at it.
    SettingsAt(String),
    /// The dock's Settings: opens the settings window, or closes it.
    ToggleSettings,
    /// "N more in Settings": the window, open.
    OpenSettings,
    /// The dock's Hide and Show.
    ToggleDrawings,
    /// Capture, or its countdown in the dock: now, after the delay, or never mind.
    Capture,
    /// What a button of the settings window does. The dock's power sign is the window's Start and Stop.
    Window(WindowAction),
}

/// All that something made from a plugin's drawing can do. It is a type of its own so that nothing else can be given to such an element by mistake: `overlay` makes
/// what it draws of a plugin with this one alone. A second kind here would let a plugin, or the page that sends its drawing, do more on the player's computer.
#[derive(Debug, Clone, PartialEq)]
pub enum FromPlugin {
    /// The plugin's own button, or a row of its table that can be clicked: the plugin is told the id.
    Click { plugin: String, id: String },
}

/// What the buttons of the settings window do. `SettingsWindow::act` does what changes only the window itself.
#[derive(Debug, Clone, PartialEq)]
pub enum WindowAction {
    Close,
    /// Chooses a plugin in the list.
    Choose(String),
    /// Moves the list by so many rows.
    ScrollList(i64),
    /// Whether this overlay draws a plugin, or one of its groups; without a group, all of it. The window also remembers which switch was pressed.
    Show {
        plugin: String,
        group: Option<String>,
        shown: bool,
    },
    /// A plugin's Start and Stop.
    Start {
        plugin: String,
        on: bool,
    },
    /// Opens something of a plugin's, or of LeafPeek's own when the owner is "core".
    Open {
        what: Target,
        owner: String,
    },
    /// The text size, times this.
    Resize(f64),
    /// The seconds before a capture, by so many more or fewer; None for back to 0.
    SetDelay(Option<i64>),
    HideAll,
    ShutDown,
}

/// What can be opened from the settings window and from the web page.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Target {
    /// The settings file.
    Configure,
    Logs,
    /// The folder of the captures.
    Screenshots,
    /// The web page where an issue is reported.
    Report,
    /// LeafPeek's own page in the browser.
    Page,
}

impl Target {
    /// Python's word for it.
    pub fn word(self) -> &'static str {
        match self {
            Self::Configure => "configure",
            Self::Logs => "logs",
            Self::Screenshots => "screenshots",
            Self::Report => "report",
            Self::Page => "page",
        }
    }
}

/// What a drag moves, and where that stood when it was drawn. The place it is dragged to is counted from there.
#[derive(Debug, Clone, PartialEq)]
pub struct Drag {
    pub what: Dragged,
    /// In pixels of the game's picture.
    pub x: f64,
    pub y: f64,
    /// Pixels of the picture for one pixel of the game's interface, when it was drawn.
    pub scale: f64,
}

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Dragged {
    Dock,
    SettingsWindow,
    Card(String),
}

/// What a turn of the mouse's wheel scrolls: a card, not past `most`, the last position of the drawing it came from.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wheel {
    pub card: String,
    pub most: usize,
}
