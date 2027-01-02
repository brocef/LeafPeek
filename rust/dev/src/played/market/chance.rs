//! Evenings by chance. Many were tried against planted faults (`write-played market --tries`), and those stay that notice one which no other run does.

use types::{DraggedItem, Json, Object};

use super::evening::{AVENGER, BAZLUD, CLEAN_BAZLUD, Evening, ME, Mouse, Offer, Scene, Shop, TO_SELL, Thing, hand, letters_of, own, shop, thing};
use crate::played::Run;
use crate::played::messages::Chance;
use crate::played::playing::DATABASE;

/// The numbers of the evenings that are in the book.
pub const KEPT: [u64; 13] = [51, 69, 73, 98, 133, 144, 145, 146, 151, 155, 183, 186, 235];

const THINGS: [Thing; 7] = [thing("Opal"), thing("Garnet"), thing("Lupin Doll"), thing("Kumbi Throwing Stars"), BAZLUD, CLEAN_BAZLUD, AVENGER];
const PAUSES: [f64; 10] = [0.25, 0.25, 0.25, 0.25, 0.5, 0.5, 0.6, 0.75, 2.0, 2.5];

fn offer(chance: &mut Chance) -> Offer {
    let item = chance.of(&THINGS).unwrap_or(BAZLUD);
    let price = if item.numbers.is_some() || item.name.ends_with("Stars") { 300_000 } else { 90 } * (10 + chance.below(5) as i64) / 10;
    (item.name, price, chance.of(&[0, 1, 1, 5, 9]).unwrap_or(1), chance.of(&[1, 1, 1, 10]).unwrap_or(1))
}

struct Market {
    chance: Chance,
    evening: Evening,
    shops: Vec<Shop>,
}

impl Market {
    fn pause(&mut self) -> f64 {
        self.chance.of(&PAUSES).unwrap_or(0.25)
    }

    fn see(&mut self, scene: &Scene) {
        let after = self.pause();
        self.evening.see(after, scene);
    }

    fn item(&mut self) -> Thing {
        self.chance.of(&THINGS).unwrap_or(BAZLUD)
    }

    /// A drag that is mostly as it should be.
    fn drags(&mut self, scene: &Scene) {
        let (item, slot) = (self.item(), 8);
        let twin = if self.chance.percent(40) { THINGS.into_iter().find(|one| one.name == item.name && one.improved != item.improved) } else { None };
        let (mut part, mut tab) = ("whole", item.tab());
        for _ in 0..1 + self.chance.below(3) {
            let (at_edge, one) = (self.chance.percent(40), twin.filter(|_| self.chance.percent(40)).unwrap_or(item));
            let on = if self.chance.percent(85) { slot } else { 9 };
            let odd = Scene { numbers_unread: self.chance.percent(10), name_unread: self.chance.percent(6), mouse_unknown: self.chance.percent(8), ..scene.clone() };
            self.see(&Scene { mouse: Some(Mouse::Slot(one, on, at_edge)), ..odd });
            if self.chance.percent(12) {
                self.see(scene);
            }
        }
        match self.chance.below(12) {
            0 => part = "40",
            1 => tab = "deco",
            _ => {}
        }
        let mut last = self.chance.percent(80);
        for _ in 0..1 + self.chance.below(3) {
            let mouse = self.chance.of(&[Some(slot), Some(slot), None, Some(4)]).unwrap_or(None);
            let other = self.item();
            let mut fits: Vec<(i64, Thing)> = [(slot, item), (9, item), (12, other)].into_iter().filter(|_| self.chance.percent(50)).collect();
            let mut unknown: Vec<i64> = [7, slot, 20].into_iter().filter(|_| self.chance.percent(30)).collect();
            if last && self.chance.percent(60) {
                (fits, unknown, last) = (vec![(slot, item)], Vec::new(), false);
            }
            fits.retain(|(slot, _)| !unknown.contains(slot));
            let mut held = hand(item, mouse, &fits, &unknown);
            (held.part, held.tab) = (Some(part.to_owned()), Some(tab.into()));
            if self.chance.percent(5) {
                held.hand = Some("open".into());
            }
            if self.chance.percent(4) {
                held.description = true;
            }
            self.see(&Scene { hand: Some(held), ..scene.clone() });
        }
        let ticked = self.chance.of(&[None, Some(true), Some(false), Some(tab != "etc"), Some(tab == "equip"), Some(tab == "equip")]).unwrap_or(None);
        let mut corner = TO_SELL;
        for _ in 0..2 + self.chance.below(5) {
            if self.chance.percent(20) {
                corner = (self.chance.below(1134) as i64, self.chance.below(626) as i64);
            }
            let shop = scene.shop.clone().filter(|_| self.chance.percent(85));
            let open = DraggedItem { hand: Some("open".into()), fits: vec![], ..hand(item, Some(3), &[], &[]) };
            let held = match self.chance.below(10) {
                0 => Some(hand(item, None, &[(3, item)], &[])),
                1 => Some(hand(item, None, &[], &[3])),
                2 => Some(DraggedItem { fits: hand(item, None, &[(3, item)], &[]).fits, ..open }),
                3 | 4 => Some(open),
                _ => None,
            };
            self.see(&Scene { shop, hand: held, to_sell: Some((corner, ticked)), ..Scene::default() });
        }
        self.see(scene);
    }

    /// The window "Character Info", which mostly tells the truth.
    fn asks_for_the_name(&mut self, scene: &Scene, name: &'static str) {
        for _ in 0..1 + self.chance.below(5) {
            let seller = if self.chance.percent(85) { name } else { "SellerC" };
            let info = self.chance.of(&[("same", Some(seller)), ("same", Some(seller)), ("same", Some(seller)), ("other", None), ("not_enough", None)]);
            let info_unread = self.chance.percent(10);
            self.see(&Scene { info: info.filter(|_| !info_unread), info_unread, ..scene.clone() });
        }
    }

    fn visits(&mut self) {
        let which = self.chance.below(self.shops.len() as u64);
        let Some(mut now) = self.shops.get(which).cloned() else { return };
        let name = now.seller;
        for _ in 0..3 + self.chance.below(10) {
            let scene = Scene { shop: Some(now.clone()), ..Scene::default() };
            match self.chance.below(20) {
                0..=2 => now.seller = if now.seller.is_some() { None } else { name },
                3 => now.title = if now.title.is_some() { None } else { Some("Wares") },
                4 => now.buttons = !now.buttons && name != Some(ME),
                5 | 18 => {
                    let right = letters_of(name.unwrap_or("SellerA"));
                    let wrong = [("W", 24), ("S", 20), ("k", 40)].map(|(letter, column)| (letter.to_owned(), column));
                    let all = if self.chance.percent(60) { right } else { wrong.to_vec() };
                    now.letters = all.into_iter().filter(|_| self.chance.percent(50)).collect();
                }
                6 => {
                    if let Some(row) = self.chance.of(&(0..now.rows.len()).collect::<Vec<_>>()).and_then(|row| now.rows.get_mut(row)) {
                        row.2 = (row.2 - 1).max(0);
                    }
                }
                7 => {
                    let more = offer(&mut self.chance);
                    now.rows.push(more);
                    now.rows.truncate(5);
                }
                8..=10 if name.is_some() => self.asks_for_the_name(&scene, name.unwrap_or(ME)),
                11 => {
                    let times = 1 + self.chance.below(3);
                    for _ in 0..times {
                        let after = self.chance.of(&[0.5, 2.0, 2.45, 2.5, 2.55, 4.0]).unwrap_or(0.5);
                        self.evening.see(after, &Scene { coin_hidden: true, ..scene.clone() });
                    }
                }
                17 => match self.chance.below(5) {
                    0 => self.evening.no_picture(1.0 + self.chance.below(4) as f64),
                    1 => {
                        let after = self.chance.of(&[0.5, 2.45, 2.5, 2.55, 4.0]).unwrap_or(0.5);
                        self.evening.see(after, &Scene { not_looked_for: &["player_shop"], ..scene.clone() });
                    }
                    2 => now.unread = if now.unread.is_empty() { vec![self.chance.below(now.rows.len() as u64)] } else { Vec::new() },
                    3 => self.evening.server = self.chance.of(&[None, Some("Windia"), Some("Bera")]).unwrap_or(None),
                    _ => self.evening.channel = self.chance.of(&[None, Some(1), Some(2), Some(3)]).unwrap_or(None),
                },
                19 => now.page = if now.page.0 == 0 { (1, 2) } else { (0, 2) },
                12..=13 => self.drags(&scene),
                14..=15 => {
                    let row = self.chance.below(now.rows.len() as u64);
                    let item = now.rows.get(row).and_then(|row| THINGS.into_iter().find(|item| item.name == row.0));
                    let numbers_unread = self.chance.percent(20);
                    (0..3).for_each(|_| self.see(&Scene { mouse: item.map(|item| Mouse::Row(item, row)), numbers_unread, ..scene.clone() }));
                }
                16 => self.evening.watch(10.0, &scene),
                _ => (0..4).for_each(|_| self.see(&scene)),
            }
        }
        (now.letters, now.unread, now.page) = (Vec::new(), Vec::new(), (0, 1));
        (now.seller, now.title) = (name, Some(now.title.unwrap_or("Wares")));
        if let Some(shop) = self.shops.get_mut(which) {
            *shop = now;
        }
        if self.chance.percent(25) {
            let name = self.item().name;
            let asked = if self.chance.percent(50) { name } else { name.get(..3).unwrap_or(name) };
            self.evening.writing.input_if_drawn("search", asked);
            self.evening.draws();
            self.evening.writing.click_if_drawn(&format!("item 1 {name}"));
            self.evening.draws();
            if self.chance.percent(40) {
                self.evening.writing.click_if_drawn("all items");
                self.evening.draws();
            }
        }
        match self.chance.below(4) {
            0 => {}
            1 => self.see(&Scene::default()),
            _ => self.evening.nothing(),
        }
    }
}

pub fn evening(number: u64) -> Run {
    on(format!("market by chance {number}"), number, None)
}

/// The evening of this number, on this database if there is one.
pub fn on(name: String, number: u64, database: Option<Json>) -> Run {
    let mut chance = Chance(number.wrapping_mul(0x9e37_79b9_7f4a_7c15) ^ 0x5e11);
    let mut evening = Evening::start(name);
    database.into_iter().for_each(|database| evening.writing.beside().laid.set(DATABASE, Object::new().with("database", database)));
    evening.hello();
    (evening.scale, evening.text_size) = (1 + chance.below(2) as i64, chance.of(&[1.0, 1.0, 1.5, 2.0]).unwrap_or(1.0));
    let sellers = [("Wares", Some("SellerA")), ("Wares", Some("SellerB")), ("Other wares", Some("SellerC")), ("Third wares", None)];
    let mut shops: Vec<Shop> = sellers.into_iter().map(|(title, seller)| shop(title, seller, &(0..=chance.below(4)).map(|_| offer(&mut chance)).collect::<Vec<_>>())).collect();
    let mine: Vec<Offer> = (0..=chance.below(3)).map(|_| offer(&mut chance)).collect();
    shops.push(own(chance.percent(40), &mine));
    let mut market = Market { chance, evening, shops };
    for _ in 0..2 + market.chance.below(4) {
        market.visits();
        if market.chance.percent(6) {
            market.evening.writing.message(types::protocol::send::goodbye());
            market.evening.hello();
        }
    }
    market.evening.ends()
}
