//! A made-up player at the market: what stands on the screen, picture by picture, and the messages that the host makes of it.

use engine::CaptureReason;
use helpers::shop_window::hovered_points;
use reader::name_box::said_of;
use reader::tables::items;
use types::protocol::send;
use types::{CharacterInfo, Description, DraggedItem, Equipment, EquipmentNumbers, Fitting, Gender, PlayerShop, PlayerShopRow, Stat, ToSell, UnreadPart, Value};

use crate::played::Run;
use crate::played::messages::{Bar, HERO, Shown, Writing, titled};
use crate::played::playing::Of;
use crate::played::seen::Whereabouts;

pub const START: f64 = 1_798_000_000.0;
pub const ME: &str = "HeroA";
/// The shop's place in the picture, and that of the window "To sell".
const SHOP: (i64, i64) = (100, 50);
pub const TO_SELL: (i64, i64) = (700, 320);
const PICTURE: (i64, i64) = (1366, 768);
/// How far the names of made-up items' pictures go: 3 pixels, of which the last is not the item's own.
const NOT_ITS_OWN: &str = "------";

/// A row of a shop: the item, its price, how many there are (0: sold) and how many a bundle has.
pub type Offer = (&'static str, i64, i64, i64);

#[derive(Debug, Clone)]
pub struct Shop {
    pub title: Option<&'static str>,
    pub seller: Option<&'static str>,
    /// Why the seller does not read.
    pub covered: bool,
    pub letters: Vec<(String, i64)>,
    pub rows: Vec<Offer>,
    /// The page of its list, and how many there are.
    pub page: (usize, usize),
    /// Which page it is does not read.
    pub page_unread: bool,
    /// Another player's: its buttons BUY ITEM and SELLER INFO.
    pub buttons: bool,
    pub own_open: Option<bool>,
    pub moved: i64,
    /// The rows that do not read.
    pub unread: Vec<usize>,
}

pub fn shop(title: &'static str, seller: Option<&'static str>, rows: &[Offer]) -> Shop {
    let (title, letters) = (Some(title), Vec::new());
    Shop { title, seller, covered: true, letters, rows: rows.to_vec(), page: (0, 1), page_unread: false, buttons: true, own_open: None, moved: 0, unread: Vec::new() }
}

pub fn own(open: bool, rows: &[Offer]) -> Shop {
    Shop { buttons: false, own_open: Some(open), ..shop("My wares", Some(ME), rows) }
}

/// Each stat with its total and what was added.
type Stats = &'static [(&'static str, i64, i64)];

/// An item under the mouse, as its description shows it: the number behind its name, its type, its stats, and the enhancements left.
#[derive(Debug, Clone, Copy)]
pub struct Thing {
    pub name: &'static str,
    pub improved: i64,
    pub gender: Option<Gender>,
    pub numbers: Option<(&'static str, Stats, i64)>,
}

pub const fn thing(name: &'static str) -> Thing {
    Thing { name, improved: 0, gender: None, numbers: None }
}

pub const BAZLUD: Thing = Thing { improved: 7, numbers: Some(("Dagger", &[("Weapon Attack", 71, 9)], 0)), ..thing("Bazlud") };
pub const CLEAN_BAZLUD: Thing = Thing { numbers: Some(("Dagger", &[("Weapon Attack", 62, 0)], 7)), ..thing("Bazlud") };
pub const AVENGER: Thing = Thing {
    improved: 6,
    gender: Some(Gender::F),
    numbers: Some(("Outfit", &[("DEX", 9, 3), ("LUK", 10, 10), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0)], 0)),
    ..thing("Blue Avenger")
};

impl Thing {
    /// Its tab in the inventory.
    pub fn tab(self) -> &'static str {
        match items::named(self.name, None).map(|item| item.category) {
            Some(items::Category::Equip) => "equip",
            Some(items::Category::Use) => "use",
            Some(items::Category::Setup) => "setup",
            _ => "etc",
        }
    }

    /// A made-up picture of it, of three pixels. Two pieces of one name look alike.
    pub fn look(self) -> String {
        let sum = self.name.bytes().fold(0x0012_3456_u32, |sum, byte| (sum * 31 + u32::from(byte)) % 0x00ff_ffff);
        format!("{sum:06x}{:06x}{NOT_ITS_OWN}", sum ^ 0x0055_aa55)
    }

    fn described(self) -> String {
        self.look().replace(NOT_ITS_OWN, "e1dfd5")
    }

    /// As a browser sends it: the lowest digit of each pixel's red is another one.
    fn a_little_off(self) -> String {
        let other = |(at, digit): (usize, char)| if at % 6 == 5 { char::from_digit(digit.to_digit(16).unwrap_or_default() ^ 1, 16).unwrap_or(digit) } else { digit };
        self.described().chars().enumerate().map(other).collect()
    }
}

/// Where the mouse is.
#[derive(Debug, Clone, Copy)]
pub enum Mouse {
    /// On a row of the shop.
    Row(Thing, usize),
    /// On a slot of the inventory. `at_edge`: its description touches the picture's edge.
    Slot(Thing, i64, bool),
}

/// What stands on the screen.
#[derive(Debug, Clone, Default)]
pub struct Scene {
    pub shop: Option<Shop>,
    pub mouse: Option<Mouse>,
    /// What the inventory's reader says of the closed hand; None where no inventory is open.
    pub hand: Option<DraggedItem>,
    /// The corner of the window "To sell", and whether its box is ticked.
    pub to_sell: Option<((i64, i64), Option<bool>)>,
    /// What the window "Character Info" says of the shop's seller, with the name that it proves.
    pub info: Option<(&'static str, Option<&'static str>)>,
    /// Something lies over the coin by which a shop is found.
    pub coin_hidden: bool,
    /// The description's numbers did not read.
    pub numbers_unread: bool,
    /// The description's name did not read, though its numbers did.
    pub name_unread: bool,
    /// Nobody knows whether the mouse is where the description puts it.
    pub mouse_unknown: bool,
    /// The window "Character Info" is found, and does not read.
    pub info_unread: bool,
    /// The browser sent a picture without the parts in which these are read, so what was read before stands.
    pub not_looked_for: &'static [&'static str],
    /// The inventory's tab and part, where they are not the item's own tab as a whole. None: they do not read.
    pub view: Option<(Option<&'static str>, Option<&'static str>)>,
}

pub struct Evening {
    pub writing: Writing,
    pub now: f64,
    pub scale: i64,
    pub text_size: f64,
    pub server: Option<&'static str>,
    pub channel: Option<i64>,
    /// The window "Change Channel" is open.
    pub choosing: bool,
    /// Since when the character has been on the channel that the window shows.
    pub since: Option<f64>,
    /// None: the status bar is out of sight.
    pub me: Option<Bar>,
    /// The market's room. None: the minimap is out of sight.
    pub room: Option<&'static str>,
    /// The pictures come from a browser: the inventory says whether the mouse is where the description puts it, and its pictures are only near the game's.
    pub browser: bool,
    /// The hand on a slot of the inventory is closed already.
    pub closed: bool,
}

/// The letters of this name with the columns of its line in a shop where the game draws them.
pub fn letters_of(name: &str) -> Vec<(String, i64)> {
    let at = |(place, letter): (usize, char)| {
        let seen = |column| (letter.to_string(), column);
        (0..85).map(seen).find(|seen| said_of(name, std::slice::from_ref(seen), 85).agree == [place])
    };
    name.chars().enumerate().filter_map(at).collect()
}

/// Slots of the inventory of which one can be the item at the hand, and those of which nobody can say it.
pub fn hand(item: Thing, mouse: Option<i64>, fits: &[(i64, Thing)], unknown: &[i64]) -> DraggedItem {
    let fits = fits.iter().map(|(slot, item)| Fitting { slot: *slot, picture: item.look() }).collect();
    DraggedItem { hand: Some("closed".into()), mouse, tab: Some(item.tab().into()), part: Some("whole".into()), fits, unknown: unknown.to_vec(), ..DraggedItem::default() }
}

fn row((name, price, count, per_bundle): Offer, number: usize) -> PlayerShopRow {
    let item = items::named(name, None);
    let id = item.and_then(items::Item::id).map(i64::from);
    let category = item.map(|item| item.category.name().into());
    PlayerShopRow { name: name.to_owned(), id, category, count, per_bundle, price, sold: count == 0, place: Some((5, 156 + 40 * number as i64, 199, 36)) }
}

impl Evening {
    pub fn new(name: impl Into<String>) -> Self {
        let mut evening = Self::start(name);
        evening.hello();
        evening
    }

    /// Nothing was sent yet.
    pub fn start(name: impl Into<String>) -> Self {
        let mut writing = Writing::new(Of::Market, name);
        writing.beside().clock = Some(START);
        Self {
            writing,
            now: START,
            scale: 1,
            text_size: 1.0,
            server: Some("Windia"),
            channel: Some(1),
            choosing: false,
            since: None,
            me: Some(HERO),
            room: Some("Free Market <1>"),
            browser: false,
            closed: false,
        }
    }

    pub fn hello(&mut self) {
        self.writing.hello(super::settings(-10, 10, 7));
    }

    pub fn see(&mut self, after: f64, scene: &Scene) {
        self.now += after;
        let mut shown = Shown::at(self.now);
        (shown.scale, shown.text_size) = (self.scale, self.text_size);
        if let Some(me) = &self.me {
            shown.bar(me);
        }
        if let Some(room) = self.room {
            shown.map(titled("Hidden Street", room));
        }
        shown.at = Whereabouts { server: self.server.map(str::to_owned), channel: self.channel, in_window: self.choosing, since: self.since };
        if let Some(one) = scene.shop.as_ref().filter(|_| !scene.coin_hidden) {
            let all = one.rows.len();
            let read = Shop { rows: one.rows.clone(), ..one.clone() };
            let buttons = one.buttons;
            shown.set(
                "player_shop",
                Value::PlayerShop(PlayerShop {
                    title: read.title.map(str::to_owned),
                    seller: read.seller.map(str::to_owned),
                    rows: read.rows.into_iter().enumerate().map(|(number, offer)| (!one.unread.contains(&number)).then(|| row(offer, number))).collect(),
                    first_row_visible: (!one.page_unread).then_some(one.page.0 == 0),
                    last_row_visible: (!one.page_unread).then_some(one.page.0 + 1 == one.page.1),
                    scroll_position: (!one.page_unread).then_some(62 * one.page.0 as i64),
                    covered: (0..all).map(|number| one.unread.contains(&number).then_some(true)).collect(),
                    price_end_covered: vec![false; all],
                    text_in_view: vec![true; all],
                    own_open: one.own_open,
                    buy_item: buttons,
                    seller_unread: one.seller.is_none().then(|| if one.covered { "covered" } else { "in_view" }.into()),
                    seller_letters: one.letters.clone(),
                    seller_info: buttons,
                }),
            );
            shown.area("player_shop", (SHOP.0 + one.moved, SHOP.1, 512, 400), "");
        }
        if scene.coin_hidden {
            shown.unread.push(UnreadPart { reader: "player_shop", part: "panel", code: "coin_hidden", facts: Vec::new(), place: None });
        }
        self.under_the_mouse(&mut shown, scene);
        if let Some((answer, seller)) = scene.info {
            shown.set("character_info", Value::CharacterInfo(CharacterInfo { seller: seller.map(str::to_owned), answer: answer.into() }));
            shown.area("character_info", (640, 90, 270, 230), "");
        }
        if scene.info_unread {
            shown.area("character_info", (640, 90, 270, 230), "unreadable");
        }
        if let Some(((x, y), bundle)) = scene.to_sell {
            shown.set("to_sell", Value::ToSell(ToSell { bundle, room: (PICTURE.0 - x - 232, PICTURE.1 - y - 142) }));
            shown.area("to_sell", (x, y, 232, 142), "");
        }
        shown.looked.readings.retain(|name, _| !scene.not_looked_for.contains(name));
        shown.looked.unseen.extend(scene.not_looked_for);
        // The clock can be set back
        if after < 0.0 { self.writing.picture_as_timed(shown) } else { self.writing.picture(shown) }
    }

    /// Time passes, and no picture comes.
    pub fn no_picture(&mut self, after: f64) {
        self.now += after;
        self.writing.no_picture(self.now, CaptureReason::Minimized);
    }

    fn under_the_mouse(&self, shown: &mut Shown, scene: &Scene) {
        let mut inventory = scene.hand.clone().map(|hand| DraggedItem { near: self.browser, ..hand });
        let Some(mouse) = scene.mouse else {
            inventory.into_iter().for_each(|inventory| shown.set("dragged_item", Value::DraggedItem(inventory)));
            return;
        };
        let (item, place, at_edge, at) = match mouse {
            Mouse::Row(item, row) => {
                // The box opens where it says that the mouse is on the row's lower half
                let (at, from) = ((150, 156 + 40 * row as i64 + 28), hovered_points((0, 0, 0, 0))[0]);
                (item, (at.0 - from.0, at.1 - from.1, 224, 250), false, at)
            }
            Mouse::Slot(item, slot, at_edge) => (item, (600, 180, 224, 200), at_edge, (860 + 36 * (slot % 5), 170 + 36 * (slot / 5))),
        };
        if let Mouse::Slot(_, slot, _) = mouse {
            let (tab, part) = scene.view.unwrap_or((Some(item.tab()), Some("whole")));
            inventory = Some(DraggedItem {
                hand: Some(if self.closed { "closed" } else { "open" }.into()),
                mouse: Some(slot),
                tab: tab.map(Into::into),
                part: part.map(str::to_owned),
                description: true,
                described: Some(if self.browser { item.a_little_off() } else { item.described() }),
                near: self.browser,
                at_description: self.browser.then_some(!scene.mouse_unknown),
                ..DraggedItem::default()
            });
        }
        let known = items::named(item.name, None);
        let id = known.and_then(|known| known.id().or_else(|| known.of_gender(item.gender?)));
        let gender = item.gender.map(Into::into);
        let read = item.numbers.filter(|_| !scene.numbers_unread);
        let stat = |&(name, total, added): &(&str, i64, i64)| Stat { name: name.to_owned(), total, added };
        let equipment = read.map(|(kind, stats, enhancements)| Equipment {
            kind: kind.to_owned(),
            attack_speed: None,
            requirements: Vec::new(),
            jobs: Vec::new(),
            stats: stats.iter().map(stat).collect(),
            enhancements,
        });
        if !scene.name_unread {
            let one = Description { name: item.name.to_owned(), improved: item.improved, gender, id: id.map(i64::from), equipment, place: Some(place), at_edge };
            shown.set("descriptions", Value::Descriptions(vec![one]));
        }
        let numbers = EquipmentNumbers {
            stats: read.map(|(_, stats, _)| stats.iter().map(stat).collect()),
            enhancements: read.map(|(.., left)| left),
            kind: item.numbers.map(|(kind, ..)| kind.to_owned()),
            name: (!scene.name_unread).then(|| item.name.to_owned()),
            improved: (!scene.name_unread).then_some(item.improved),
            gender: item.gender.map(Into::into),
            place,
            at_edge,
            mouse: (!scene.mouse_unknown && !self.browser).then_some(at),
        };
        shown.set("equipment_numbers", Value::EquipmentNumbers(vec![numbers]));
        shown.area("descriptions", (SHOP.0, SHOP.1, 1100, 700), "");
        inventory.into_iter().for_each(|inventory| shown.set("dragged_item", Value::DraggedItem(inventory)));
    }

    /// The same scene in pictures a quarter of a second apart, for so many seconds.
    pub fn watch(&mut self, seconds: f64, scene: &Scene) {
        (0..(seconds * 4.0).round() as i32).for_each(|_| self.see(0.25, scene));
    }

    /// The host draws again at once, so what a click does shows.
    pub fn draws(&mut self) {
        self.now += 0.05;
        self.writing.same_picture(self.now);
    }

    pub fn searches(&mut self, text: &str) {
        self.writing.input("search", text);
        self.draws();
    }

    pub fn clicks(&mut self, id: &str) {
        self.writing.click(id);
        self.draws();
    }

    pub fn turns(&mut self, table: &str, offset: i64) {
        self.writing.page(table, offset);
        self.draws();
    }

    /// So long that the shop before is surely gone.
    pub fn nothing(&mut self) {
        (0..4).for_each(|_| self.see(1.5, &Scene::default()));
    }

    /// A shop is looked at for some seconds and closed.
    pub fn visit(&mut self, shop: Shop) {
        self.watch(3.0, &Scene { shop: Some(shop), ..Scene::default() });
        self.nothing();
    }

    /// The item of this slot is pointed at and dragged, and the window opens and stands still.
    pub fn drag(&mut self, item: Thing, into: Option<&Shop>, corner: (i64, i64), ticked: Option<bool>) {
        let scene = Scene { shop: into.cloned(), ..Scene::default() };
        for _ in 0..2 {
            self.see(0.25, &Scene { mouse: Some(Mouse::Slot(item, 8, false)), ..scene.clone() });
        }
        self.see(0.25, &Scene { hand: Some(hand(item, Some(8), &[], &[7, 8, 9])), ..scene.clone() });
        self.see(0.25, &Scene { hand: Some(hand(item, None, &[(8, item)], &[])), ..scene.clone() });
        for _ in 0..3 {
            self.see(0.25, &Scene { to_sell: Some((corner, ticked)), ..scene.clone() });
        }
    }

    pub fn ends(mut self) -> Run {
        self.writing.message(send::goodbye());
        self.writing.done()
    }
}
