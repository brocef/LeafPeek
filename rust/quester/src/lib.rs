//! Party Quester: in the stages of a party quest that ask for items, how many of them the player holds, how old that number is, and the same of the party
//! that a page hands it (`party`). Follows `leafpeek/plugins/party_quester/main.py`.

mod party;
mod stacks;
mod words;

use plugin::protocol::{Event, State};
use plugin::{Button, Drawn, Failure, Given, Input, Kit, Part, Plugin, Row, Section};
use reader::tables::items;
use types::{Json, Object};

use party::{Count, Counts, Handed, MOST, Members, ago, can_count_twice, table};
use stacks::{Etc, Number, Open, Slot, TAB, alike};
use words::{grouped, typed};

const DUST: i64 = 4_001_024;
const COUPON: i64 = 4_001_001;
const PASS: i64 = 4_001_002;
/// The items that a quest asks for, with their names in the game.
const ITEMS: [(i64, &str); 3] = [(DUST, "Glowing Dust"), (COUPON, "Coupon"), (PASS, "Pass")];
const WHERE: [&str; 2] = ["Forgotten Hollow's party quest: The Dimlit Path (Glowing Dust)", "Kerning City's party quest: the first and the last stage (Coupon and Pass)"];
/// Seconds after which the card asks to open the tab again.
const RENEW: f64 = 60.0;
/// Seconds within which a number that has just gone out of sight shows no age yet.
const CURRENT: f64 = 1.0;
/// The same while it reads in the newest picture. At 1 picture a second, the fewest a player can choose, they come a little more than 1 second apart.
const STILL: f64 = 3.0;
/// Where `leafpeek run` shows this, since it sends nothing itself.
const ELSEWHERE: &str = "The party's counts are on leafpeek.app, which passes them between players.";
/// On the card, where it takes one line.
const TWICE: &str = "Just handed over? Then it can count twice for a while";
const WRONG: &str = "Type a whole number from 0 to 9,999";
const MOVE_AWAY: &str = "Move the inventory away from the edge, then point again";

type Item = (i64, &'static str);

/// What a map's stage asks for, by the map's ID.
fn stage(map: Option<i64>) -> Vec<Item> {
    let [dust, coupon, pass] = ITEMS;
    match map {
        Some(80_004_400) => vec![dust],
        Some(80_000_000 | 80_000_400) => vec![coupon, pass],
        _ => Vec::new(),
    }
}

/// Whether the map is one of a quest's: Kerning City's, and Forgotten Hollow's.
fn in_a_quest(map: Option<i64>) -> bool {
    matches!(map, Some(80_000_000..=80_000_600 | 80_004_000..=80_004_900))
}

/// What the plugin's buttons do, each for an item's ID.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Action {
    /// "I have none".
    None(i64),
    /// The number that was typed.
    Typed(i64),
}

pub struct PartyQuester {
    /// Whether LeafPeek runs inside a web page, where it learns nothing and the page itself passes the party's numbers on.
    in_a_web_page: bool,
    etc: Etc,
    /// The stage's items; None while no map was read.
    asked: Option<Vec<Item>>,
    character: Option<String>,
    /// The item for which something was typed that is no number.
    wrong: Option<i64>,
    now: f64,
    /// When the newest picture was taken.
    picture: Option<f64>,
    at_edge: bool,
    handed: Handed,
}

fn row(text: impl Into<String>) -> Row<Action> {
    Row::text(text).wrap()
}

impl PartyQuester {
    pub fn new(in_a_web_page: bool) -> Self {
        Self {
            in_a_web_page,
            etc: Etc::new(ITEMS.map(|(_, name)| name.to_owned())),
            asked: None,
            character: None,
            wrong: None,
            now: 0.0,
            picture: None,
            at_edge: false,
            handed: Handed::default(),
        }
    }

    // What happens

    /// Called with every state, before anything is drawn.
    fn see(&mut self, state: &State) {
        (self.now, self.picture) = (state.time, state.picture_time);
        if let Some(map) = state.value("map") {
            let place = map.get("id").and_then(Json::whole);
            self.asked = Some(stage(place));
            if !in_a_quest(place) {
                self.forget();
            }
        }
        if let Some(who) = state.value("character_name_folded").and_then(Json::text)
            && self.character.as_deref() != Some(who)
        {
            if self.character.is_some() {
                self.forget();
            }
            self.character = Some(who.to_owned());
        }
        self.etc.see(state.time, open(state).as_ref());
        self.at_edge = self.points_from_the_edge(state);
    }

    fn forget(&mut self) {
        self.etc.forget();
        self.wrong = None;
    }

    fn type_number(&mut self, item: i64, text: &str) {
        let count = typed(text).filter(|count| *count <= MOST);
        self.wrong = if count.is_none() { Some(item) } else { None };
        if let (Some(count), Some((_, name))) = (count, ITEMS.iter().find(|(id, _)| *id == item)) {
            self.etc.set_typed(name, count);
        }
    }

    /// Whether the mouse is on one of the stage's items, or on one that looks like it, and the game moved the description away from it, so that it does not
    /// say which slot is meant.
    fn points_from_the_edge(&self, state: &State) -> bool {
        let shown = |name| state.values.get(name).filter(|value| value.visible).map(|value| &value.value);
        let tab = shown("inventory").and_then(|inventory| inventory.get("tab")).and_then(Json::text);
        let first = shown("descriptions").and_then(Json::list).and_then(<[Json]>::first);
        let Some(first) = first.filter(|_| tab == Some(TAB)) else { return false };
        let name = first.get("name").and_then(Json::text).unwrap_or_default();
        first.get("at_edge").and_then(Json::truth) == Some(true) && self.stage().iter().any(|(_, its)| alike(its).contains(name))
    }

    // What the player sees

    /// The stage's items; none also while no map was read.
    fn stage(&self) -> Vec<Item> {
        self.asked.clone().unwrap_or_default()
    }

    /// The panel: on the game, in the stages that ask for items alone. The party stands first: a card shows 14 lines, and what the player is asked to do
    /// takes up to 8 of them in Kerning City.
    fn card(&mut self) -> Vec<Part<Action>> {
        let mut found = self.party(&self.stage(), true);
        found.extend(self.own(true));
        found
    }

    /// The player's own numbers of the stage. With the party's table beside them, only those of which there is more to say than stands in it.
    fn own(&mut self, buttons: bool) -> Vec<Part<Action>> {
        let in_a_party = !self.members().is_empty();
        let mut found = Vec::new();
        for item in self.stage() {
            let rows = self.rows(item, buttons.then(|| format!("none {}", item.0)));
            if !(in_a_party && rows.len() == 1 && self.etc.number(item.1).is_some()) {
                found.extend(rows.into_iter().map(Part::from));
            }
        }
        found
    }

    fn members(&mut self) -> Members {
        let mut own = Counts::new();
        for (item, name) in ITEMS {
            if let Some(number) = self.etc.number(name) {
                own.insert(item, Count { count: number.count, age: self.age(&number).trunc(), typed: number.typed, at_least: number.at_least });
            }
        }
        self.handed.counts(self.now, &own)
    }

    /// The party's numbers of these items, and what the page says of the party. That dust can count twice stands on the card too, where there is one table;
    /// the two of Kerning City leave no room for it.
    fn party(&mut self, of: &[Item], narrow: bool) -> Vec<Part<Action>> {
        if of.is_empty() {
            return Vec::new();
        }
        let members = self.members();
        let mut found = table(&members, of, COUPON, narrow);
        if narrow && matches!(of, [(DUST, _)]) && can_count_twice(&members, DUST) {
            found.push(row(TWICE).into());
        }
        if !self.handed.note.is_empty() {
            found.push(row(self.handed.note.as_str()).tone("warning").into());
        }
        found
    }

    /// The card on a web page's Overview.
    fn glance(&mut self) -> Vec<Part<Action>> {
        let stage = self.stage();
        if stage.is_empty() {
            return std::iter::once("Its card appears in these stages:").chain(WHERE).map(|line| row(line).into()).collect();
        }
        let mut found = self.own(false);
        found.extend(self.party(&stage, false));
        found
    }

    /// The plugin's own page. Where no map reads, as from a browser with the game at normal size, it offers all three items.
    fn page(&mut self) -> Vec<Part<Action>> {
        let of = if self.stage().is_empty() { ITEMS.to_vec() } else { self.stage() };
        let mut party = self.party(&of, false);
        if !self.members().is_empty() {
            let twice = "The numbers stand here as each player's LeafPeek says. What was handed over can count twice until both have looked at their inventory again.";
            party.push(row(twice).into());
        }
        let mut found: Vec<Part<Action>> = Vec::new();
        if !party.is_empty() {
            found.push(Section::new("Your party", party).into());
        }
        let elsewhere = (!self.in_a_web_page).then(|| row(ELSEWHERE).into());
        if self.asked.as_ref().is_some_and(Vec::is_empty) {
            found.extend(self.glance());
            found.extend(elsewhere);
            return found;
        }
        for (item, name) in of {
            let mut parts: Vec<Part<Action>> = self.rows((item, name), None).into_iter().map(Part::from).collect();
            parts.push(Input::new(format!("typed {item}"), "Set", Action::Typed(item)).placeholder(format!("How many you hold: {name}")).into());
            let wrong = if self.wrong == Some(item) { WRONG } else { "" };
            parts.push(Row::new(vec![wrong.into(), none(format!("no {item}"), item).into()]).wrap().into());
            found.push(Section::new(name, parts).into());
        }
        found.push(row("A number that is read takes the place of the one you typed.").into());
        found.extend(elsewhere);
        found
    }

    /// `button`: the ID of the button "I have none", or None for a list without it.
    fn rows(&mut self, (item, name): Item, button: Option<String>) -> Vec<Row<Action>> {
        let Some(number) = self.etc.number(name) else {
            if self.etc.pointed_at(name) {
                return vec![row(format!("{name}: open the Etc tab with the mouse off the inventory, so that its number can be read"))];
            }
            let asks = row(self.asks(name)).tone("warning");
            return std::iter::once(asks).chain(button.map(|id| Row::new(vec![none(id, item).into()]).wrap())).collect();
        };
        let (old, said) = (self.age(&number), format!("{name}: {}", grouped(number.count)));
        let mut found = if number.typed {
            vec![row(format!("{said}, typed {}", ago(self.now - number.read_at))).tone("remembered")]
        } else if old > 0.0 {
            vec![row(format!("{said}, seen {}", ago(old))).tone("remembered")]
        } else {
            vec![Row::text(said).tone("neutral")]
        };
        if !number.typed && old > RENEW {
            found.push(row("Open the Etc tab to renew"));
        }
        if number.at_least {
            found.push(row(if self.at_edge { MOVE_AWAY } else { "Another item looks the same. Point at it too" }).tone("warning"));
        }
        found
    }

    /// What the player is to do so that the number of this item can be read.
    fn asks(&self, name: &str) -> String {
        if self.at_edge {
            MOVE_AWAY.to_owned()
        } else if !items::picture_known(name) {
            // `leafpeek run` learns it from the mouse on it; in a web page nothing is learned
            if self.in_a_web_page {
                format!("Type how many you hold on Party Quester's page: {name}")
            } else {
                format!("Open the Etc tab and point at your {name}, or type how many you hold on Party Quester's page")
            }
        } else if self.etc.lost(name) {
            format!("Not sure any more which is your {name}. Point at it again and hold the mouse still")
        } else {
            format!("Open the Etc tab, point at your {name} and hold the mouse still")
        }
    }

    /// How many seconds ago the number was read or typed; 0 while it reads. It grows also when no more pictures come.
    fn age(&self, number: &Number) -> f64 {
        let old = (self.now - number.read_at).max(0.0);
        let reads = !number.typed && self.picture.is_some_and(|picture| number.read_at >= picture);
        if old >= if reads { STILL } else { CURRENT } { old } else { 0.0 }
    }

    // What programs and pages get, such as one that passes the numbers on to a party

    /// Each item's number as it is on the card, with its age in whole seconds and whether it can be more; `count` null means that there is none. The form is
    /// fixed: players with LeafPeek 0.3 are in one party with those who have this one.
    fn told(&mut self) -> Json {
        let counts: Vec<Json> = ITEMS.into_iter().map(|(item, name)| self.told_of(item, name).into()).collect();
        let asked = self.asked.as_ref().map_or(Json::Null, |asked| asked.iter().map(|(item, _)| Json::from(*item)).collect());
        Object::new().with("party_quest", Object::new().with("asked", asked).with("counts", counts)).into()
    }

    fn told_of(&mut self, item: i64, name: &str) -> Object {
        let found = Object::new().with("item", item).with("name", name);
        match self.etc.number(name) {
            None => found.with("count", Json::Null).with("age", Json::Null).with("how", Json::Null).with("at_least", false),
            Some(number) => {
                let found = found.with("count", number.count).with("age", self.age(&number) as i64);
                found.with("how", if number.typed { "typed" } else { "read" }).with("at_least", number.at_least)
            }
        }
    }
}

fn none(id: String, item: i64) -> Button<Action> {
    Button::new("I have none", Action::None(item)).id(id)
}

/// The inventory of a state, if it is in sight.
fn open(state: &State) -> Option<Open> {
    let inventory = state.values.get("inventory").filter(|inventory| inventory.visible)?;
    let part = state.values.get("inventory_part").filter(|part| part.visible && part.read_at >= inventory.read_at);
    let described = state.values.get("descriptions").filter(|shown| shown.visible).and_then(|shown| shown.value.list());
    Some(Open {
        tab: inventory.value.get("tab").and_then(Json::text).map(str::to_owned),
        slots: inventory.value.get("slots").and_then(Json::list).unwrap_or_default().iter().map(Slot::read).collect(),
        read_at: inventory.read_at,
        looked_at: state.looked_at("inventory")?,
        part: part.and_then(|part| stacks::Part::read(&part.value)),
        described: described.is_some_and(|shown| !shown.is_empty()),
    })
}

impl Plugin for PartyQuester {
    type Action = Action;

    /// Another character, whose name perhaps did not read.
    fn event(&mut self, event: &Event, _: &mut Kit) -> Result<(), Failure> {
        let reason = event.data.get("reason").and_then(Json::text).unwrap_or_default();
        if event.kind == "stint_ended" && reason.starts_with("character") {
            self.forget();
        }
        Ok(())
    }

    fn act(&mut self, action: Action, given: Given, _: &mut Kit) -> Result<(), Failure> {
        match (action, given) {
            (Action::None(item), _) => self.type_number(item, "0"),
            (Action::Typed(item), Given::Text(text)) => self.type_number(item, &text),
            (Action::Typed(_), _) => {}
        }
        Ok(())
    }

    /// What the page has of the party. It is dropped by what the page hands over next, and when the party is over.
    fn handed(&mut self, data: &Json, _: &mut Kit) -> Result<(), Failure> {
        self.handed = Handed::read(data, self.now);
        Ok(())
    }

    fn draw(&mut self, state: &State, _: &mut Kit) -> Result<Vec<Drawn<Action>>, Failure> {
        self.see(state);
        Ok(self.card().into_iter().map(Drawn::from).collect())
    }

    fn web_panel(&mut self, _: &State, _: &mut Kit) -> Result<Option<Vec<Part<Action>>>, Failure> {
        Ok(Some(self.page()))
    }

    fn overview(&mut self, _: &State, _: &mut Kit) -> Result<Option<Vec<Part<Action>>>, Failure> {
        Ok(Some(self.glance()))
    }

    fn has_overview(&self) -> bool {
        true
    }

    /// Of the state that was drawn, as in Python, where `draw` fills in what `data` gave.
    fn data_at_the_end(&mut self, _: Json, _: &mut Kit) -> Json {
        self.told()
    }
}

#[cfg(test)]
mod tests {
    use plugin::{Around, Runner};
    use types::Json;

    use super::PartyQuester;

    /// Players with LeafPeek 0.3 and 0.4 are in one party, so the text itself is held: its fields in this order, and whole numbers without a point.
    #[test]
    fn what_is_shared_has_exactly_the_text_that_python_sends() -> Result<(), String> {
        let mut runner = Runner::new(PartyQuester::new(true), Around::for_tests());
        let mut sent = |message: &str| -> Result<String, String> {
            let answers = runner.receive(&Json::parse(message)?)?;
            Ok(answers.last().and_then(|answer| answer.get("data")).map_or(String::new(), Json::written))
        };
        let state = |time: &str| {
            format!(
                r#"{{"type": "state", "time": {time}, "values": {{"map": {{"value": {{"id": 80004400}}, "read_at": 1.0, "visible": true}}}}, "areas": {{}}, "scale": 1, "text_size": 1.0}}"#
            )
        };
        let none = |item: i64, name: &str| format!(r#"{{"item": {item}, "name": "{name}", "count": null, "age": null, "how": null, "at_least": false}}"#);
        let others = format!("{}, {}", none(4_001_001, "Coupon"), none(4_001_002, "Pass"));
        let told = |dust: &str| format!(r#"{{"party_quest": {{"asked": [4001024], "counts": [{dust}, {others}]}}}}"#);
        assert_eq!(sent(&state("1.0"))?, told(&none(4_001_024, "Glowing Dust")));
        assert_eq!(
            sent(r#"{"type": "input", "id": "typed 4001024", "text": "1,200"}"#)?,
            told(r#"{"item": 4001024, "name": "Glowing Dust", "count": 1200, "age": 0, "how": "typed", "at_least": false}"#)
        );
        assert_eq!(sent(&state("6.75"))?, told(r#"{"item": 4001024, "name": "Glowing Dust", "count": 1200, "age": 5, "how": "typed", "at_least": false}"#));
        Ok(())
    }
}
