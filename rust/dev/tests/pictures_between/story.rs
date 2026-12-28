//! The looks of the proof, and between them pictures as wrong as they can be: for each rule of the list `pace-rules.md` that counts, records or decides, what
//! its column "Test that shows it" asks for, as far as a made picture can show it.

use super::made::{Look, What};
use super::scenes::{BAG, BAR, Bag, Bar, SHOP, Scene, Shop, bag, shop};

/// Where the mouse points for the item in a row of the shop, and for one in a slot of the bag.
fn on_row(row: i64) -> (i64, i64) {
    (SHOP.0 + 60, SHOP.1 + 170 + 40 * row)
}

fn on_slot(slot: i64) -> (i64, i64) {
    (BAG.0 + 16 + 36 * (slot % 5), BAG.1 + 60 + 34 * (slot / 5))
}

#[derive(Default)]
pub struct Story(pub Vec<Look>);

impl Story {
    fn look(&mut self, what: &Scene, between: &Scene) {
        self.any(What::Shows(what.clone()), What::Shows(between.clone()));
    }

    fn any(&mut self, what: What, between: What) {
        self.0.push(Look { what, between, late: 0.0, sends: &[] });
    }

    /// The same look with each of these behind it, once.
    fn with(&mut self, what: &Scene, between: &[Scene]) {
        between.iter().for_each(|between| self.look(what, between));
    }

    /// The same, with each of these behind two looks in a row: a rule that asks for the same twice has it twice.
    fn twice(&mut self, what: &Scene, between: &[Scene]) {
        between.iter().for_each(|between| (0..2).for_each(|_| self.look(what, between)));
    }

    /// Enough of the same look for 10 seconds to pass, after which a visit is written again.
    fn slowly(&mut self, what: &Scene, between: &[Scene]) {
        for between in between.iter().cycle().take(8) {
            self.look(what, between);
            self.last().late = 1.5;
        }
    }

    fn last(&mut self) -> &mut Look {
        self.0.last_mut().unwrap()
    }
}

/// The disturbances of the status bar: they fit to every scene of play.
fn wrong_bars(play: &Scene) -> Vec<Scene> {
    let bar = play.bar.unwrap();
    let with = |bar: Bar| Scene { bar: Some(bar), ..play.clone() };
    vec![
        with(Bar { exp: "42,808[7.70%]", ..bar }),                                                   // a fall of the EXP
        with(Bar { exp: "528,089[95.03%]", ..bar }),                                                 // a jump
        with(Bar { level: "49", exp: "1,089[0.18%]", ..bar }),                                       // another level
        with(Bar { name: "Snowhut3", ..bar }),                                                       // another character
        with(Bar { hp: "[0/1513]", ..bar }),                                                         // dead
        with(Bar { hp: "[4/1513]", mp: "[1242/1242]", ..bar }),                                      // signs of a player
        Scene { bar: None, ..play.clone() },                                                         // covered as a whole
        Scene { covers: vec![(363, 752, 40, 12), (747, 737, 30, 12)], ..play.clone() },              // a part of the name and of the EXP covered
        with(Bar { level: "48", exp: "9,421[1.55%]", hp: "[1513/1513]", mp: "[1242/1242]", ..bar }), // a level-up
    ]
}

pub fn story() -> Vec<Look> {
    let mut story = Story::default();
    let black = Scene { black: true, ..Scene::default() };
    let sign = |sign| Scene { before: Some(sign), ..Scene::default() };
    let before = |channels| Scene { channels: Some(channels), ..sign("channels") };
    let kerning = Scene { bar: Some(BAR), map: Some("Kerning City"), ..Scene::default() };
    let henesys = Scene { map: Some("Henesys"), ..kerning.clone() };
    let window = |of: &Scene, window| Scene { window: Some(window), ..of.clone() };

    // Before play. While the channels are shown looks come faster, with nothing between them.
    story.with(&sign("login"), &[before("Windia 5"), before("Windia 5"), kerning.clone(), black.clone()]);
    for _ in 0..3 {
        story.look(&before("Windia 27"), &black);
    }
    story.with(&sign("characters"), &[before("Windia 5"), before("Zenith 12"), before("Zenith 12"), sign("login"), kerning.clone()]);
    story.with(&black, &[before("Windia 5"), before("Zenith 12"), before("Zenith 12"), kerning.clone()]);

    // Play: the name, the map and the channel, whose window was open
    story.with(&kerning, &[before("Zenith 12"), black.clone(), henesys.clone()]);
    story.twice(&kerning, &wrong_bars(&kerning));
    story.twice(&window(&kerning, "28"), &[window(&kerning, "18")]);
    story.twice(&kerning, &[window(&kerning, "18"), henesys.clone(), black.clone(), Scene { map: None, ..kerning.clone() }]);

    // Hunting: the EXP rises, and messages come and fade
    story.last().sends = &[r#"{"type": "click", "plugin": "progression_tracker", "id": "Start session"}"#];
    let came = [
        (0, "You received EXP (+100)"),
        (3, "You received EXP (+100)"),
        (6, "You have gained mesos (+1380)"),
        (9, "Orange Potion x1 earned. (Use)"),
        (12, "You received EXP (+100)"),
        (15, "Leaf x5 earned. (Etc)"),
    ];
    let exps = ["428,089[77.04%]", "428,189[77.05%]", "428,289[77.07%]", "428,389[77.09%]"];
    let hunting = |at: u32, strange: Option<&'static str>, exp| {
        let messages = came.iter().rev().filter(|(from, _)| *from <= at).map(|(from, text)| (*text, 1000 - 40 * (at - from)));
        let messages: Vec<_> = strange.map(|text| (text, 1000 - 40 * (at % 5))).into_iter().chain(messages).take(6).collect();
        Scene { bar: Some(Bar { exp, ..BAR }), messages, ..kerning.clone() }
    };
    for at in 0..20 {
        let exp = exps[[0, 3, 12].iter().filter(|from| **from <= at).count()];
        let right = hunting(at, None, exp);
        let strange = match at % 5 {
            0 | 1 => hunting(at, Some("Qwerty Blade x1 earned. (Etc)"), exp),
            2 => hunting(at, Some("You received EXP (+900)"), exps[3]),
            3 => Scene { messages: Vec::new(), ..right.clone() },
            _ => hunting(at, Some("You received EXP (+100)"), exp),
        };
        story.look(&right, &strange);
    }

    // In development mode a report of it is asked for. It is taken some seconds later
    story.last().sends = &[r#"{"type": "click", "plugin": "development", "id": "Report"}"#];
    story.look(&kerning, &henesys);
    story.last().sends = &[r#"{"type": "click", "plugin": "development", "id": "Hover not counted"}"#];

    // A level more, and then a death with its loss
    let level = Scene { bar: Some(Bar { level: "48", exp: "9,421[1.55%]", hp: "[1513/1513]", mp: "[1242/1242]", ..BAR }), ..kerning.clone() };
    story.twice(&level, &[kerning.clone(), black.clone()]);
    let dead = Scene { bar: Some(Bar { hp: "[0/1513]", ..level.bar.unwrap() }), ..level.clone() };
    let lost = Scene { bar: Some(Bar { exp: "1,089[0.18%]", ..dead.bar.unwrap() }), ..level.clone() };
    story.with(&dead, &[level.clone(), kerning.clone()]);
    story.with(&lost, &[level.clone(), kerning.clone(), dead.clone()]);
    let play = Scene { bar: Some(Bar { level: "48", exp: "1,089[0.18%]", ..BAR }), ..kerning.clone() };
    story.twice(&play, &[lost, level]);

    // The bag, on two of its tabs, and the item under the mouse
    let with = |bag: Bag| Scene { bag: Some(bag), ..play.clone() };
    let full: Vec<_> = (0..24).map(|slot| (slot, "Red Potion 100")).collect();
    let covered = Scene { covers: vec![(BAG.0, BAG.1 + 44, 100, 60)], ..with(bag(&[(0, "Red Potion 100"), (1, "White Potion 40")])) };
    let first = with(bag(&[(0, "Red Potion 100"), (1, "White Potion 40")]));
    let less = with(bag(&[(0, "Red Potion 99"), (1, "White Potion 40"), (2, "unknown 1")]));
    let few = with(bag(&[(0, "Red Potion 10"), (1, "White Potion 4")]));
    let swapped = with(bag(&[(0, "White Potion 40"), (1, "Red Potion 99"), (2, "unknown 1")]));
    story.twice(&first, &[few.clone(), with(bag(&[])), with(bag(&full)), covered, with(bag(&[(0, "Red Potion 100"), (1, "White Potion 40"), (2, "unknown 2")]))]);
    story.twice(&less, &[few, swapped, play.clone()]);
    let hovered = |slot, item| Scene { item: Some((item, on_slot(slot))), ..less.clone() };
    story.twice(&hovered(2, "Iron Ore"), &[hovered(2, "Bronze Ore"), hovered(0, "Iron Ore"), hovered(1, "Bronze Ore")]);
    // Two nearly equal pictures, of which one has the pointer's hand on the description. Why it does not read is the only answer that goes by the picture before
    let under = |what| Scene { item: Some((what, (500, 200))), ..play.clone() };
    story.twice(&under("under something"), &[under("under the hand")]);
    let etc = |slots: &[(usize, &'static str)]| with(Bag { window: "bag etc", slots: slots.to_vec() });
    let dust = etc(&[(0, "Leaf 7"), (4, "Glowing Dust 2"), (7, "unknown 3")]);
    story.twice(
        &dust,
        &[etc(&[(0, "Leaf 7"), (4, "Glowing Dust 5")]), etc(&[(0, "Glowing Dust 2"), (4, "Leaf 7")]), etc(&[]), Scene { item: Some(("Leaf", on_slot(4))), ..dust.clone() }],
    );
    let scrolled = |window| with(Bag { window, slots: vec![(0, "Red Potion 99")] });
    story.twice(&scrolled("bag top"), &[scrolled("bag end"), scrolled("bag middle")]);

    // An NPC's shop
    let npc = |npc| Scene { npc: Some(npc), ..play.clone() };
    story.twice(&npc("three"), &[npc("other"), npc("one"), play.clone()]);

    // The market: another player's shop, whose wares sell
    let market = Scene { map: Some("Free Market <3>"), ..play.clone() };
    story.twice(&window(&market, "28"), &[window(&market, "18")]);
    story.with(&market, &[henesys.clone(), window(&market, "18")]);
    let sells = |rows: &[&'static str]| Scene { shop: Some(shop("Seller7", rows)), ..market.clone() };
    let of = |seller, rows: &[&'static str]| Scene { shop: Some(shop(seller, rows)), ..market.clone() };
    let all = sells(&["avenger", "potion 12", "leaf 690", "avenger2", "ore 3"]);
    let wrong_shops = |right: &Scene| {
        vec![
            sells(&["avenger", "potion 2", "leaf 69", "avenger2", "ore 3"]), // counts that lost a digit
            sells(&["avenger misread", "potion 12", "leaf 690", "avenger2", "ore 3"]),
            sells(&["avenger", "potion sold", "leaf 690", "avenger2", "ore sold"]),
            sells(&["potion 12", "leaf 690", "avenger2", "ore 3"]), // the first is gone, the others moved up
            of("Trader9", &["bow", "white"]),
            of("Quarmby7", &["bow", "white"]),
            Scene { shop: Some(Shop { button: Some("open"), ..shop("Seller7", &["avenger", "potion 12"]) }), ..market.clone() }, // the own shop's button
            sells(&["avenger"]),                                                                                                 // still being drawn
            sells(&[]),
            Scene { covers: vec![(SHOP.0, SHOP.1 + 150, 230, 60)], ..right.clone() },
            market.clone(), // closed
            black.clone(),
        ]
    };
    story.twice(&all, &wrong_shops(&all));
    let sold = sells(&["avenger", "potion 10", "leaf 690", "avenger2", "ore sold"]);
    story.twice(&sold, &wrong_shops(&sold));
    story.slowly(&sold, &wrong_shops(&sold));

    // The mouse on its wares
    let hover = |row, item| Scene { item: Some((item, on_row(row))), ..sold.clone() };
    story.twice(&hover(0, "Blue Avenger (+6)"), &[hover(0, "Dark Pilfer"), hover(3, "Blue Avenger"), hover(0, "Blue Avenger")]);
    story.twice(&sold, &[hover(3, "Blue Avenger (+6)")]);
    story.twice(&hover(3, "Blue Avenger"), &[hover(3, "Blue Avenger (+6)"), hover(0, "Blue Avenger"), of("Trader9", &["bow", "white"])]);
    story.twice(&sold, &[of("Trader9", &["bow", "white"]), market.clone(), sign("login")]);

    // A list that is longer than its window
    let part = |scroll, rows: &[&'static str]| Scene { shop: Some(Shop { scroll, ..shop("Trader9", rows) }), ..market.clone() };
    let top = part("0", &["bow", "white", "leaf 690", "ore 3", "potion 12", "avenger"]);
    let end = part("186", &["white", "leaf 690", "ore 3", "potion 12", "avenger", "avenger2"]);
    let middle = part("93", &["avenger2", "bow", "ore 3", "white", "potion 2", "leaf 69"]);
    story.twice(&top, &[end.clone(), middle.clone(), part("0", &["bow", "white", "leaf 69", "ore sold", "potion 2", "avenger"])]);
    story.twice(&end, &[top, middle, part("186", &["white", "leaf 690", "ore 3", "potion sold", "avenger sold", "avenger2"])]);
    story.with(&market, &[end.clone(), end]);

    // The player's own shop, first while it is being stocked
    let own = |button, rows: &[&'static str]| Scene { shop: Some(Shop { button: Some(button), ..shop("Quarmby7", rows) }), ..market.clone() };
    let stocking = own("stocking", &["bow", "white", "potion 12"]);
    story.twice(&stocking, &[own("stocking", &["bow", "white", "potion 2"]), own("open", &["bow"]), own("stocking", &[]), market.clone()]);
    let open = own("open", &["bow", "white", "potion 12"]);
    let sales = own("open", &["bow", "white", "potion 10"]);
    for right in [&open, &sales] {
        story.twice(
            right,
            &[
                stocking.clone(),
                own("open", &["bow", "white", "potion 2"]),
                own("open", &["bow", "white", "potion sold"]),
                own("plain", &["bow", "white", "potion 12"]),
                of("Seller7", &["leaf 690"]),
            ],
        );
    }
    story.slowly(&sales, &[own("open", &["bow", "white", "potion sold"])]);
    story.twice(&market, &[sales.clone(), all]);
    story.last().late = 3.0; // the visit is over

    // Away: nothing happens for longer than two minutes, but for signs of a player in between
    story.look(&market, &play);
    story.last().late = 1.0;
    for between in wrong_bars(&market) {
        story.look(&market, &between);
        story.last().late = 14.0;
    }
    story.twice(&market, &[npc("one"), sales]);

    story.last().sends = &[r#"{"type": "click", "plugin": "progression_tracker", "id": "End"}"#];

    // What goes wrong between looks, and in the looks themselves
    let shows = |scene: &Scene| What::Shows(scene.clone());
    for between in [What::Same, What::Fails, What::OtherSize, What::Late] {
        story.any(shows(&market), between);
        (0..5).for_each(|_| story.look(&market, &kerning));
    }
    let hurt = Scene { bar: Some(Bar { hp: "[4/1513]", ..market.bar.unwrap() }), ..market.clone() };
    for what in [What::Late, What::Fails, What::Error, What::Minimized, What::Gone] {
        for between in [&kerning, &hurt] {
            story.look(&market, between);
            story.any(what.clone(), shows(&kerning));
            story.any(what.clone(), shows(&kerning));
            story.look(&market, &kerning);
        }
    }

    // Really another character
    let other = Scene { bar: Some(Bar { name: "Snowhut3", ..BAR }), map: Some("Henesys"), ..Scene::default() };
    story.twice(&other, &[play.clone(), kerning.clone(), black]);

    // A picture between breaks LeafPeek off: from here on there are looks alone
    story.any(shows(&other), What::Breaks);
    (0..4).for_each(|_| story.look(&other, &kerning));
    story.0
}

/// The same with the pictures between two looks given as looks of their own: two in a row, as at 20 a second.
pub fn all_as_looks(story: &[Look]) -> Vec<Look> {
    let with_its_own = |(number, look): (usize, &Look)| {
        let next = story.get(number + 1).unwrap_or(look);
        let own = [look, next].map(|of| Look { what: of.between.clone(), late: 0.0, sends: &[], ..look.clone() });
        std::iter::once(look.clone()).chain(own.into_iter().filter(|own| matches!(own.what, What::Shows(_))))
    };
    story.iter().enumerate().flat_map(with_its_own).collect()
}
