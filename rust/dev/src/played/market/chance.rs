//! Evenings by chance. Many were tried against planted faults (`write-played market --tries`), and those stay that notice one which no other run does.

use super::evening::{AVENGER, BAZLUD, CLEAN_BAZLUD, Evening, ME, Mouse, Offer, Scene, Shop, TO_SELL, Thing, hand, own, shop, thing};
use crate::played::Run;
use crate::played::messages::Chance;

/// The numbers of the evenings that are in the book.
pub const KEPT: [u64; 0] = [];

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
        let item = self.item();
        let slot = 8;
        for _ in 0..1 + self.chance.below(3) {
            let at_edge = self.chance.percent(30);
            let on = if self.chance.percent(90) { slot } else { 9 };
            self.see(&Scene { mouse: Some(Mouse::Slot(item, on, at_edge)), ..scene.clone() });
        }
        for _ in 0..self.chance.below(4) {
            let mouse = self.chance.of(&[Some(slot), Some(slot), None, Some(4)]).unwrap_or(None);
            let other = self.item();
            let fits: Vec<(i64, Thing)> = [(slot, item), (9, item), (slot, other)].into_iter().filter(|_| self.chance.percent(55)).collect();
            let unknown: Vec<i64> = [7, slot, 20].into_iter().filter(|_| self.chance.percent(30)).collect();
            self.see(&Scene { hand: Some(hand(item, mouse, &fits, &unknown)), ..scene.clone() });
        }
        self.see(&Scene { hand: Some(hand(item, None, &[(slot, item)], &[])), ..scene.clone() });
        let ticked = self.chance.of(&[None, Some(true), Some(false), Some(item.tab() == "equip")]).unwrap_or(None);
        let mut corner = TO_SELL;
        for _ in 0..1 + self.chance.below(6) {
            if self.chance.percent(20) {
                corner = (self.chance.below(1134) as i64, self.chance.below(626) as i64);
            }
            let shop = scene.shop.clone().filter(|_| self.chance.percent(85));
            self.see(&Scene { shop, to_sell: Some((corner, ticked)), ..Scene::default() });
        }
        self.see(scene);
    }

    /// The window "Character Info", which mostly tells the truth.
    fn asks_for_the_name(&mut self, scene: &Scene, name: &'static str) {
        for _ in 0..1 + self.chance.below(5) {
            let seller = if self.chance.percent(85) { name } else { "SellerC" };
            let info = self.chance.of(&[("same", Some(seller)), ("same", Some(seller)), ("same", Some(seller)), ("other", None), ("not_enough", None)]);
            self.see(&Scene { info, ..scene.clone() });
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
                5 => {
                    let letters = [("W", 24), ("S", 20), ("k", 40)].map(|(letter, column)| (letter.to_owned(), column));
                    now.letters = if self.chance.percent(50) { Vec::new() } else { letters.into_iter().filter(|_| self.chance.percent(60)).collect() };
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
                11 => (0..1 + self.chance.below(4)).for_each(|_| self.see(&Scene { coin_hidden: true, ..scene.clone() })),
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
        now.letters = Vec::new();
        (now.seller, now.title) = (name, Some(now.title.unwrap_or("Wares")));
        if let Some(shop) = self.shops.get_mut(which) {
            *shop = now;
        }
        match self.chance.below(4) {
            0 => {}
            1 => self.see(&Scene::default()),
            _ => self.evening.nothing(),
        }
    }
}

pub fn evening(number: u64) -> Run {
    let mut chance = Chance(number.wrapping_mul(0x9e37_79b9_7f4a_7c15) ^ 0x5e11);
    let mut evening = Evening::new(format!("market by chance {number}"));
    (evening.scale, evening.text_size) = (1 + chance.below(2) as i64, chance.of(&[1.0, 1.0, 1.5, 2.0]).unwrap_or(1.0));
    let sellers = [("Wares", Some("SellerA")), ("Wares", Some("SellerB")), ("Other wares", Some("SellerC")), ("Third wares", None)];
    let mut shops: Vec<Shop> = sellers.into_iter().map(|(title, seller)| shop(title, seller, &(0..=chance.below(4)).map(|_| offer(&mut chance)).collect::<Vec<_>>())).collect();
    let mine: Vec<Offer> = (0..=chance.below(3)).map(|_| offer(&mut chance)).collect();
    shops.push(own(chance.percent(40), &mine));
    let mut market = Market { chance, evening, shops };
    for _ in 0..5 + market.chance.below(6) {
        market.visits();
        if market.chance.percent(6) {
            market.evening.writing.message(types::protocol::send::goodbye());
            market.evening.hello();
        }
    }
    market.evening.ends()
}
