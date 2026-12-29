//! The shops of other players whose seller's name does not read: what their rows cost is kept without a name.
//!
//! A look is one such shop window for as long as it stays in sight under one title. It is no visit, since nothing tells for certain which visits are of one shop: no
//! sale is found by it, and nothing of it ever goes to a seller. In the prices, looks with one title are one shop, and give way to a seller with that title
//! (`crate::prices::Recorded`).
//!
//! The player's own shop can have its name covered as well, and its button "Open Store" too. So a row counts only from a picture that shows "BUY ITEM" beside it,
//! the button that only another player's shop has. A picture before or after says nothing: the own shop can have stood there. After the own shop no look begins
//! until the shop was out of sight.

use std::cell::RefCell;
use std::rc::Rc;

use crate::rows::{Button, Look, Row};
use crate::small::Counted;
use crate::stocking::Page;
use crate::visit::own;
use crate::visits::{Context, WRITE_EVERY, told};

/// Seconds after which a look is written first. One that ends before with a seller's name is not kept: the name was only covered for a moment.
const FIRST: f64 = 2.0;

/// One look.
#[derive(Debug, Clone)]
pub struct OneLook {
    pub title: String,
    pub server: Option<String>,
    pub channel: Option<i64>,
    pub map: Option<String>,
    /// Wall-clock seconds.
    pub started: f64,
    pub seen: f64,
    /// Each kind of row, as many times as most seen in one picture with "BUY ITEM".
    pub rows: Counted<Row>,
    /// Its record in the store, once written.
    pub number: Option<i64>,
    /// Seconds since it began, and since it was last given to be written, both by the pictures' own time: the computer's clock can be set back meanwhile.
    age: f64,
    unwritten: f64,
}

impl OneLook {
    pub fn new(title: &str, now: f64) -> Self {
        let (title, rows) = (title.to_owned(), Counted::default());
        Self { title, server: None, channel: None, map: None, started: now, seen: now, rows, number: None, age: 0.0, unwritten: f64::INFINITY }
    }
}

/// A look that is open, or waits to be written, and goes on changing meanwhile.
pub type Shared = Rc<RefCell<OneLook>>;

/// Turns what is seen, picture by picture, into looks to write.
#[derive(Debug, Default)]
pub struct Looks {
    open: Option<Shared>,
    /// The player's own shop was seen since the shop was last out of sight.
    own: bool,
    /// When the newest picture that was taken in was taken.
    taken: Option<f64>,
    /// The time now, when the last one was taken in.
    now: f64,
    /// The page of the shop's list in sight, and the row last read at each of its places: one that is covered for a moment is still there.
    page: Option<Page>,
    rows: Vec<Option<Row>>,
    /// Whether the open look has all of these. A page on which none was read yet leaves it as it was.
    all_in_sight: bool,
}

impl Looks {
    /// Whether the shop in sight is a look that the store has, with the rows in sight: a page of its list that never showed "BUY ITEM" is not in it. It goes by the
    /// rows and not by the button, which the mouse hides now and then, so that what the panel says of it does not come and go.
    pub fn recorded(&self) -> bool {
        self.all_in_sight && self.open.as_ref().is_some_and(|open| open.borrow().number.is_some())
    }

    /// The open look's title, also while it does not read.
    pub fn title(&self) -> Option<String> {
        self.open.as_ref().map(|open| open.borrow().title.clone())
    }

    /// The look to write now, if one is. `look`: the shop when its window is seen. `picture`: when the newest picture was taken, None when none comes, on a clock
    /// that never goes back. The same picture again changes nothing, and neither does an older one: the host's state can still have the time of the picture before
    /// the one that a shop was read in.
    pub fn see(&mut self, look: Option<&Look>, context: &Context, now: f64, picture: Option<f64>) -> Option<Shared> {
        if picture.zip(self.taken).is_some_and(|(picture, taken)| picture <= taken) {
            return None;
        }
        // Without pictures' times a clock that was set back counts as no time
        let passed = picture.zip(self.taken).map_or(now - self.now, |(picture, taken)| picture - taken).max(0.0);
        (self.taken, self.now) = (picture.or(self.taken), now);
        if let Some(open) = &self.open {
            let open = &mut *open.borrow_mut();
            (open.age, open.unwritten) = (open.age + passed, open.unwritten + passed);
        }
        let Some(look) = look else {
            // Where no picture comes, nobody knows what stood there meanwhile
            self.own = self.own && picture.is_none();
            return self.end();
        };
        let seller = told(look.seller.as_ref());
        if matches!(look.button, Button::Open | Button::Stocking) || own(seller.as_deref(), context.character.as_deref()) == Some(true) {
            self.own = true;
            return self.end();
        }
        if seller.is_some() {
            let short = self.open.as_ref().is_some_and(|open| open.borrow().age < FIRST);
            return self.end().filter(|_| !short);
        }
        let Some(title) = told(look.title.as_ref()).filter(|_| !self.own) else {
            self.compare(look);
            return None; // one whose title does not read adds nothing, and ends nothing
        };
        let server = told(context.server.as_ref());
        let another = |open: &Shared| {
            let open = open.borrow();
            open.title != title || (open.server.is_some() && server.is_some() && open.server != server)
        };
        let ended = if self.open.as_ref().is_some_and(another) { self.end() } else { None };
        let shared = Rc::clone(self.open.get_or_insert_with(|| Rc::new(RefCell::new(OneLook::new(&title, now)))));
        let due = {
            let open = &mut *shared.borrow_mut();
            open.seen = now;
            open.server = open.server.take().or(server);
            open.channel = context.channel.filter(|channel| *channel != 0).or(open.channel);
            open.map = told(context.map.as_ref()).or(open.map.take());
            if look.buy_item {
                Counted::of(look.read().cloned()).iter().for_each(|(row, times)| open.rows.at_least(row.clone(), times));
            }
            let due = !open.rows.is_empty() && open.age >= FIRST && open.unwritten >= WRITE_EVERY;
            if due {
                open.unwritten = 0.0;
            }
            due
        };
        self.compare(look);
        ended.or(due.then_some(shared))
    }

    /// Whether the open look has the rows in sight.
    fn compare(&mut self, look: &Look) {
        let page = look.page();
        let turned = page.is_some() && self.page.is_some() && page != self.page;
        let another = |(now, before): (&Option<Row>, &Option<Row>)| now.is_some() && before.is_some() && now != before;
        if turned || look.rows.len() != self.rows.len() || look.rows.iter().zip(&self.rows).any(another) {
            self.rows = vec![None; look.rows.len()];
        }
        self.page = page.or(self.page.take());
        look.rows.iter().zip(&mut self.rows).filter(|(now, _)| now.is_some()).for_each(|(now, kept)| kept.clone_from(now));
        let has = |row: &Row| self.open.as_ref().is_some_and(|open| open.borrow().rows.count(row) > 0);
        if self.rows.iter().any(Option::is_some) {
            self.all_in_sight = self.rows.iter().flatten().all(has);
        }
    }

    /// Ends the open look, and gives it when there is something to write.
    pub fn end(&mut self) -> Option<Shared> {
        (self.page, self.rows) = (None, Vec::new());
        self.open.take().filter(|open| !open.borrow().rows.is_empty())
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    const TITLE: &str = "Cheap wares";
    const ME: &str = "Hero A";

    fn row(name: &str) -> Option<Row> {
        Some(Row { name: name.into(), id: None, category: "Etc".into(), price: 100, per_bundle: 1, count: 1, sold: false })
    }

    /// Another player's shop with these rows, whose name does not read.
    fn shop(rows: &[&str]) -> Look {
        Look { title: Some(TITLE.into()), rows: rows.iter().map(|name| row(name)).collect(), button: Button::Unread, buy_item: true, ..Look::default() }
    }

    /// The same with the button covered.
    fn covered(rows: &[&str]) -> Look {
        Look { buy_item: false, ..shop(rows) }
    }

    fn own(rows: &[&str], button: Button) -> Look {
        Look { button, ..covered(rows) }
    }

    fn named(seller: &str) -> Look {
        Look { seller: Some(seller.into()), ..shop(&["Opal"]) }
    }

    fn context(server: Option<&str>) -> Context {
        Context { server: server.map(str::to_owned), character: Some(ME.into()), ..Context::default() }
    }

    /// The looks that these pictures give, each picture so many seconds after the first, with the names of their rows. The last picture ends with the program.
    fn play(pictures: &[(f64, Option<Look>)]) -> Vec<Vec<String>> {
        let pictures: Vec<_> = pictures.iter().map(|(at, look)| (*at, look.clone(), None)).collect();
        play_in(&pictures)
    }

    fn play_in(pictures: &[(f64, Option<Look>, Option<&str>)]) -> Vec<Vec<String>> {
        let (mut looks, mut found): (Looks, Vec<Shared>) = Default::default();
        let mut take = |shared: Option<Shared>| {
            if let Some(shared) = shared.filter(|one| !found.iter().any(|other| Rc::ptr_eq(one, other))) {
                found.push(shared);
            }
        };
        for (at, look, server) in pictures {
            take(looks.see(look.as_ref(), &context(*server), 1000.0 + at, Some(*at)));
        }
        take(looks.end());
        found.iter().map(|one| one.borrow().rows.elements().map(|row| row.name.clone()).collect()).collect()
    }

    #[test]
    fn a_shop_without_a_name_is_a_look_with_its_rows() {
        assert_eq!(play(&[(0.0, Some(shop(&["Opal", "Garnet"]))), (1.0, None)]), [["Opal", "Garnet"]]);
        // The pages of the list turned down and up, with a row at the page's end that another page has once more
        let pages = [shop(&["Opal", "Garnet"]), shop(&["Topaz", "Opal", "Opal"]), shop(&["Opal", "Garnet"])];
        let turned: Vec<_> = (0..).zip(pages).map(|(at, page)| (f64::from(at), Some(page))).collect();
        assert_eq!(play(&turned), [["Opal", "Opal", "Garnet", "Topaz"]]);
    }

    #[test]
    fn a_row_counts_only_from_a_picture_with_the_button() {
        assert_eq!(play(&[(0.0, Some(covered(&["Opal"]))), (1.0, Some(covered(&["Opal"]))), (2.0, None)]), Vec::<Vec<String>>::new());
        // Of three pages the one in the middle never showed it, neither before nor after it did
        let pages = [(0.0, Some(shop(&["Opal"]))), (1.0, Some(covered(&["Garnet"]))), (2.0, Some(covered(&["Garnet"]))), (3.0, Some(shop(&["Topaz"])))];
        assert_eq!(play(&pages), [["Opal", "Topaz"]]);
    }

    #[test]
    fn a_shop_whose_title_does_not_read_is_none() {
        let untitled = || Look { title: None, ..shop(&["Garnet"]) };
        assert_eq!(play(&[(0.0, Some(untitled())), (1.0, None)]), Vec::<Vec<String>>::new());
        assert_eq!(play(&[(0.0, Some(Look { title: Some(String::new()), ..untitled() }))]), Vec::<Vec<String>>::new());
        // It adds nothing, and ends nothing
        assert_eq!(play(&[(0.0, Some(shop(&["Opal"]))), (1.0, Some(untitled())), (2.0, Some(shop(&["Topaz"])))]), [["Opal", "Topaz"]]);
    }

    #[test]
    fn nothing_of_the_own_shop_gets_in_whichever_comes_first() {
        for button in [Button::Open, Button::Stocking] {
            assert_eq!(play(&[(0.0, Some(own(&["Pearl"], button))), (1.0, None)]), Vec::<Vec<String>>::new());
            // The other's first, and the own button reads in its third picture only
            let after =
                [(0.0, Some(shop(&["Opal"]))), (1.0, Some(covered(&["Opal", "Pearl"]))), (2.0, Some(covered(&["Opal", "Pearl"]))), (3.0, Some(own(&["Opal", "Pearl"], button)))];
            assert_eq!(play(&after), [["Opal"]]);
            // The own first, with its button covered to the end, or read before
            let mut before = vec![(0.0, Some(covered(&["Opal", "Pearl"]))), (1.0, Some(covered(&["Opal", "Pearl"]))), (2.0, Some(shop(&["Opal"])))];
            assert_eq!(play(&before), [["Opal"]]);
            before.insert(0, (-1.0, Some(own(&["Opal", "Pearl"], button))));
            assert_eq!(play(&before), Vec::<Vec<String>>::new());
            before.insert(2, (0.5, None));
            assert_eq!(play(&before), [["Opal"]]); // once the shop was out of sight
        }
    }

    #[test]
    fn after_the_own_shop_by_its_name_no_look_begins_either() {
        assert_eq!(play(&[(0.0, Some(named(ME))), (3.0, Some(shop(&["Opal"])))]), Vec::<Vec<String>>::new());
        assert_eq!(play(&[(0.0, Some(named("Seller"))), (3.0, Some(shop(&["Opal"])))]), [["Opal"]]);
    }

    #[test]
    fn a_name_that_is_covered_for_a_moment_leaves_no_look() {
        let away = |seconds: f64| {
            let every = (1..).map(|at| 10.0 + f64::from(at) * 0.25).take_while(move |at| *at < 10.0 + seconds);
            let middle = every.map(|at| (at, Some(shop(&["Opal"]))));
            let pictures: Vec<_> =
                [(0.0, Some(named("Seller"))), (10.0, Some(shop(&["Opal"])))].into_iter().chain(middle).chain([(10.0 + seconds, Some(named("Seller")))]).collect();
            play(&pictures).len()
        };
        assert_eq!((away(1.9), away(2.1)), (0, 1));
        // Without the name's return it is one, however short
        assert_eq!(play(&[(0.0, Some(shop(&["Opal"]))), (0.5, None)]).len(), 1);
    }

    #[test]
    fn a_look_ends_when_the_shop_is_out_of_sight_or_another_one() {
        let one = || Some(shop(&["Opal"]));
        assert_eq!(play(&[(0.0, one()), (1.0, one()), (2.0, one())]).len(), 1);
        assert_eq!(play(&[(0.0, one()), (1.0, None), (2.0, one())]).len(), 2);
        assert_eq!(play(&[(0.0, one()), (1.0, Some(Look { title: Some("Another".into()), ..shop(&["Garnet"]) }))]), [["Opal"], ["Garnet"]]);
        // The world becomes known, and is out of sight again: the same shop. Then it is another one
        let mut worlds = vec![(0.0, one(), None), (1.0, one(), Some("Windia")), (2.0, one(), None), (3.0, one(), Some("Windia"))];
        assert_eq!(play_in(&worlds).len(), 1);
        worlds.extend([(4.0, one(), None), (5.0, one(), Some("Bera"))]);
        assert_eq!(play_in(&worlds).len(), 2);
    }

    #[test]
    fn a_look_is_written_after_2_seconds_every_10_and_at_its_end() {
        let mut looks = Looks::default();
        let mut written = Vec::new();
        for step in 0..=100_u32 {
            let at = f64::from(step) * 0.25;
            if let Some(look) = looks.see(Some(&shop(&["Opal"])), &context(None), 1000.0 + at, Some(at)) {
                assert_eq!((look.borrow().started, look.borrow().seen), (1000.0, 1000.0 + at));
                written.push(at);
            }
        }
        assert_eq!(written, [2.0, 12.0, 22.0]);
        assert!(!looks.recorded()); // nobody gave it a number yet
        looks.open.as_ref().unwrap().borrow_mut().number = Some(1);
        assert!(looks.recorded());
        assert!(looks.see(None, &context(None), 1026.0, Some(26.0)).is_some() && !looks.recorded());
    }

    /// The host sends a state more often than pictures are taken, also one without the shop before the first picture without it.
    #[test]
    fn a_state_with_the_same_picture_changes_nothing() {
        let (mut looks, shown) = (Looks::default(), shop(&["Opal"]));
        assert!(looks.see(Some(&shown), &context(None), 1000.0, Some(5.0)).is_none());
        assert!(looks.see(None, &context(None), 1000.1, Some(5.0)).is_none());
        assert!(looks.see(None, &context(None), 1000.2, Some(6.0)).is_some());
        // An older one, beside a shop that was read in a newer picture already
        looks.see(Some(&shown), &context(None), 1000.3, Some(7.0));
        assert!(looks.see(None, &context(None), 1000.4, Some(6.5)).is_none() && looks.open.is_some());
        assert!(looks.see(None, &context(None), 1000.5, Some(6.6)).is_none() && looks.see(Some(&shown), &context(None), 1000.6, Some(7.0)).is_none());
        assert_eq!(looks.title().as_deref(), Some(TITLE));
        assert!(looks.see(None, &context(None), 1000.7, Some(8.0)).is_some());
        looks.see(Some(&shown), &context(None), 1000.8, Some(7.5)); // and none begins by one
        assert!(looks.end().is_none());
        // Where no picture comes any more, the look ends, but after the own shop nobody knows that it was out of sight
        looks.see(Some(&own(&[], Button::Open)), &context(None), 1001.0, Some(9.0));
        looks.see(None, &context(None), 1002.0, None);
        looks.see(Some(&shown), &context(None), 1003.0, Some(11.0));
        assert!(looks.end().is_none());
    }

    /// The computer's clock goes back by 100 seconds in a look, and the seller's name reads some seconds later.
    #[test]
    fn a_clock_that_is_set_back_loses_no_look() {
        for with_pictures in [true, false] {
            let picture = |at: f64| with_pictures.then_some(at);
            let mut looks = Looks::default();
            let mut written = Vec::new();
            for step in 0..=60_u32 {
                let at = f64::from(step) * 0.25;
                let now = if at < 1.0 { 1000.0 + at } else { 900.0 + at };
                if looks.see(Some(&shop(&["Opal"])), &context(None), now, picture(at)).is_some() {
                    written.push(at);
                }
            }
            // Without a picture's time the moment of the change counts as none
            assert_eq!(written, if with_pictures { [2.0, 12.0] } else { [2.25, 12.25] }, "{with_pictures}");
            let mut looks = Looks::default();
            looks.see(Some(&shop(&["Opal"])), &context(None), 1000.0, picture(0.0));
            (1..=5_u32).for_each(|at| drop(looks.see(Some(&shop(&["Opal"])), &context(None), 900.0 + f64::from(at), picture(f64::from(at)))));
            assert!(looks.see(Some(&named("Seller")), &context(None), 906.0, picture(6.0)).is_some());
        }
    }

    #[test]
    fn a_page_that_never_showed_the_button_is_not_said_to_be_recorded() {
        let (mut looks, mut at) = (Looks::default(), 0.0);
        let mut said = |look: Look| {
            at += 1.0;
            looks.see(Some(&look), &context(None), 1000.0 + at, Some(at));
            looks.open.as_ref().unwrap().borrow_mut().number = Some(1);
            looks.recorded()
        };
        assert!(said(shop(&["Opal", "Garnet"])));
        // The mouse on the button, a description over the rows, and the title out of sight
        assert!(said(covered(&["Opal", "Garnet"])) && said(covered(&["Garnet"])) && said(covered(&[])));
        assert!(said(Look { title: None, ..covered(&["Opal"]) }));
        // Another page, of which one row was on the page before
        assert!(!said(covered(&["Garnet", "Topaz"])) && !said(covered(&[])));
        assert!(!said(Look { title: None, ..shop(&["Garnet", "Topaz"]) }));
        assert!(said(covered(&["Opal"])));
        assert!(said(shop(&["Garnet", "Topaz"])) && said(covered(&["Garnet", "Topaz"])));
    }

    #[test]
    fn a_row_that_is_covered_for_a_moment_changes_no_words() {
        let (mut looks, mut at) = (Looks::default(), 0.0);
        let mut said = |rows: &[&str], scrolled: i64, buy_item: bool| {
            at += 1.0;
            let rows = rows.iter().map(|name| row(name).filter(|_| !name.is_empty())).collect();
            let page = Look { rows, first_row_visible: Some(scrolled == 0), last_row_visible: Some(false), scroll_position: Some(scrolled), buy_item, ..shop(&[]) };
            looks.see(Some(&page), &context(None), 1000.0 + at, Some(at));
            looks.open.as_ref().unwrap().borrow_mut().number = Some(1);
            looks.recorded()
        };
        assert!(said(&["Opal", "Garnet"], 0, true));
        for rows in [["Opal", "Topaz"], ["Opal", ""], ["", ""], ["", "Topaz"], ["Opal", ""]] {
            assert!(!said(&rows, 62, false), "{rows:?}");
        }
        // Back on the page before, where the same place is covered, that row says nothing any more
        assert!(said(&["Opal", ""], 0, false));
        assert!(!said(&["Opal", "Topaz"], 62, false) && said(&["Opal", "Topaz"], 62, true) && said(&["Opal", ""], 62, false));
    }
}
