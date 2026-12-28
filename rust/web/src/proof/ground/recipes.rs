//! A plugin that draws what the book's recipes say: `{"make": "Notice", "text": "x"}`. An action is a name, which the plugin notes when it is used.

use plugin::protocol::{Event, State, Unread};
use plugin::{
    About, Around, Band, Button, Cell, Chart, Chips, Choice, Drawn, Failure, Frame, Given, Input, Item, Kit, Label, Line, Notice, Number, Outline, Pairs, Part, Piece, Plugin,
    Progress, Reference, Row, Runner, Section, Series, Shape, Stat, Table, TableRow, Text, TimeRange, Value, When,
};
use types::{FromJson, Json, Object, ToJson};

type Made<T> = Result<T, Failure>;

struct Recipes {
    given: Json,
    told: Vec<Json>,
}

/// What the plugin was told: a word, and what came with it.
macro_rules! told {
    ($plugin:ident, $($what:expr),+) => { $plugin.told.push(Json::List(vec![$(Json::from($what)),+])) };
}

impl Recipes {
    fn parts(&self, name: &str) -> Made<Option<Vec<Part<String>>>> {
        self.given.get(name).filter(|recipes| !recipes.is_null()).map(|recipes| each(Some(recipes), part)).transpose()
    }
}

impl Plugin for Recipes {
    type Action = String;

    fn start(&mut self, kit: &mut Kit) -> Made<()> {
        told!(self, "start", kit.data_folder.to_string_lossy().into_owned(), kit.settings.clone(), kit.leafpeek_version.to_json());
        Ok(())
    }

    fn event(&mut self, event: &Event, _: &mut Kit) -> Made<()> {
        told!(self, "event", event.kind.as_str(), event.stint, event.time, event.sequence, event.data.clone());
        Ok(())
    }

    fn act(&mut self, action: String, given: Given, _: &mut Kit) -> Made<()> {
        match given {
            Given::Click => told!(self, "act", action),
            Given::Choice(text) | Given::Text(text) => told!(self, "act", action, text),
            Given::Offset(offset) => told!(self, "act", action, offset),
        }
        Ok(())
    }

    fn clicked(&mut self, id: &str, _: &mut Kit) -> Made<()> {
        told!(self, "clicked", id);
        Ok(())
    }

    fn handed(&mut self, data: &Json, _: &mut Kit) -> Made<()> {
        told!(self, "handed", data.clone());
        Ok(())
    }

    fn settings_changed(&mut self, kit: &mut Kit) -> Made<()> {
        told!(self, "settings", kit.settings.clone());
        Ok(())
    }

    fn end(&mut self, _: &mut Kit) -> Made<()> {
        told!(self, "end");
        Ok(())
    }

    fn draw(&mut self, state: &State, _: &mut Kit) -> Made<Vec<Drawn<String>>> {
        let values: Object = state
            .values
            .iter()
            .map(|(name, value)| (name, Json::List(vec![value.value.clone(), value.read_at.into(), value.visible.into(), state.looked_at(name).to_json()])))
            .collect();
        let areas: Object = state
            .areas
            .iter()
            .map(|(name, area)| (name, Json::List(vec![area.x.into(), area.y.into(), area.width.into(), area.height.into(), area.reason.as_str().into(), area.scale.into()])))
            .collect();
        let unread = |one: &Unread| {
            let facts: Object = one.facts.iter().map(|(name, fact)| (name.as_str(), fact.to_json())).collect();
            Json::List(vec![one.reader.as_str().into(), one.part.as_str().into(), one.code.as_str().into(), facts.into(), one.place.to_json()])
        };
        let unread: Json = state.unread.iter().map(unread).collect();
        told!(self, "draw", state.time, values, areas, state.scale, state.text_size, state.picture_time.to_json(), state.new_picture_time.to_json(), unread);
        each(self.given.get("draw"), drawn)
    }

    fn web_panel(&mut self, _: &State, _: &mut Kit) -> Made<Option<Vec<Part<String>>>> {
        self.parts("web_panel")
    }

    fn overview(&mut self, _: &State, _: &mut Kit) -> Made<Option<Vec<Part<String>>>> {
        self.parts("overview")
    }

    fn has_overview(&self) -> bool {
        self.given.get("overview").is_some_and(|recipes| !recipes.is_null())
    }

    fn data(&mut self, _: &mut Kit) -> Made<Json> {
        let data = self.given.get("data").cloned().unwrap_or(Json::Null);
        if data.get("make").is_some() { Err(error(&data)) } else { Ok(data) }
    }
}

pub fn plugin(given: &Json) -> Result<Json, String> {
    let mut runner = Runner::new(Recipes { given: given.clone(), told: Vec::new() }, Around::for_tests());
    let mut sent = Vec::new();
    for message in given.get("messages").and_then(Json::list).ok_or("no messages")? {
        sent.extend(runner.receive(message)?.iter().map(|one| Json::from(one.written())));
    }
    let told = std::mem::take(&mut runner.plugin().told);
    Ok(Object::new().with("sent", sent).with("told", told).into())
}

fn error(recipe: &Json) -> Failure {
    Failure::new(recipe.get("kind").and_then(Json::text).unwrap_or_default(), recipe.get("text").and_then(Json::text).unwrap_or_default())
}

/// A mistake of the book itself.
fn lacks(recipe: &Json, what: &str) -> Failure {
    Failure::new("Recipe", format!("{what} is missing in {}", recipe.written()))
}

fn each<T>(recipes: Option<&Json>, make: impl Fn(&Json) -> Made<T>) -> Made<Vec<T>> {
    recipes.and_then(Json::list).unwrap_or_default().iter().map(make).collect()
}

fn maybe(recipe: &Json, name: &str) -> Option<String> {
    recipe.get(name).and_then(Json::text).map(str::to_owned)
}

fn text(recipe: &Json, name: &str) -> Made<String> {
    maybe(recipe, name).ok_or_else(|| lacks(recipe, name))
}

fn truth(recipe: &Json, name: &str) -> bool {
    recipe.get(name).and_then(Json::truth).unwrap_or(false)
}

fn whole(recipe: &Json, name: &str) -> Option<i64> {
    recipe.get(name).and_then(Json::whole)
}

fn as_number(value: &Json) -> Option<Number> {
    value.whole().map(Number::Whole).or_else(|| value.number().map(Number::Fraction))
}

fn maybe_number(recipe: &Json, name: &str) -> Option<Number> {
    recipe.get(name).and_then(as_number)
}

fn number(recipe: &Json, name: &str) -> Made<Number> {
    maybe_number(recipe, name).ok_or_else(|| lacks(recipe, name))
}

/// So many numbers in a list.
fn some<const N: usize>(value: &Json) -> Made<[Number; N]> {
    let numbers: Vec<Number> = value.list().unwrap_or_default().iter().filter_map(as_number).collect();
    numbers.try_into().map_err(|_| lacks(value, "a number"))
}

fn button(recipe: &Json) -> Made<Button<String>> {
    Ok(Button { text: text(recipe, "text")?, action: text(recipe, "action")?, id: maybe(recipe, "id") })
}

fn piece(recipe: &Json) -> Made<Piece<String>> {
    recipe.text().map_or_else(|| button(recipe).map(Piece::Button), |text| Ok(Piece::from(text)))
}

fn value(recipe: &Json) -> Made<Value<String>> {
    if let Some(text) = recipe.text() {
        return Ok(text.into());
    }
    if let Some(number) = as_number(recipe) {
        return Ok(Value::Number(number));
    }
    let item = recipe.get("item").and_then(|item| item.whole().map(Item::Id).or_else(|| item.text().map(Item::from)));
    let cell = Cell {
        text: maybe(recipe, "text"),
        number: maybe_number(recipe, "number"),
        decimals: whole(recipe, "decimals"),
        price: maybe_number(recipe, "price"),
        approx: truth(recipe, "approx"),
        price_range: recipe.get("price_range").map(some).transpose()?.map(|[low, high]| (low, high)),
        time: maybe_number(recipe, "time"),
        time_form: maybe(recipe, "time_form"),
        button: recipe.get("button").map(button).transpose()?,
        spark: recipe.get("spark").and_then(Json::list).map(|spark| spark.iter().filter_map(as_number).collect()),
        unit: maybe(recipe, "unit"),
        note: maybe(recipe, "note"),
        tone: maybe(recipe, "tone"),
        strength: whole(recipe, "strength"),
        mark: maybe(recipe, "mark"),
        chip: truth(recipe, "chip"),
        hint: maybe(recipe, "hint"),
        item,
    };
    Ok(cell.into())
}

fn pair(recipe: &Json) -> Made<(String, Value<String>)> {
    match recipe.list() {
        Some([label, other]) => Ok((label.text().unwrap_or_default().to_owned(), value(other)?)),
        _ => Err(lacks(recipe, "a pair")),
    }
}

fn table_row(recipe: &Json) -> Made<TableRow<String>> {
    Ok(TableRow {
        cells: each(recipe.get("cells"), value)?,
        id: maybe(recipe, "id"),
        detail: each(recipe.get("detail"), part)?,
        tone: maybe(recipe, "tone"),
        action: maybe(recipe, "action"),
    })
}

fn table(recipe: &Json) -> Made<Table<String>> {
    Ok(Table {
        columns: each(recipe.get("columns"), |column| Ok(column.text().unwrap_or_default().to_owned()))?,
        rows: each(recipe.get("rows"), table_row)?,
        title: maybe(recipe, "title"),
        sort: whole(recipe, "sort"),
        descending: truth(recipe, "descending"),
        empty: maybe(recipe, "empty"),
        id: maybe(recipe, "id"),
        total: whole(recipe, "total"),
        offset: whole(recipe, "offset"),
        page: maybe(recipe, "page"),
        tone: maybe(recipe, "tone"),
    })
}

fn chart(recipe: &Json) -> Made<Chart> {
    let point = |point: &Json| some(point).map(|[time, value]| (time, value));
    let series = |one: &Json| {
        Ok(Series { name: text(one, "name")?, points: each(one.get("points"), point)?, style: maybe(one, "style"), tone: maybe(one, "tone"), mark: maybe(one, "mark") })
    };
    let low_and_high = |point: &Json| some(point).map(|[time, low, high]| (time, low, high));
    let band = |one: &Json| Made::Ok(Band { name: text(one, "name")?, points: each(one.get("points"), low_and_high)? });
    Ok(Chart {
        series: each(recipe.get("series"), series)?,
        title: maybe(recipe, "title"),
        kind: maybe(recipe, "kind"),
        unit: maybe(recipe, "unit"),
        band: recipe.get("band").map(band).transpose()?,
        references: each(recipe.get("references"), |one| Ok(Reference { name: text(one, "name")?, value: number(one, "value")?, tone: maybe(one, "tone") }))?,
        ranges: each(recipe.get("ranges"), |one| Ok(TimeRange { text: text(one, "text")?, seconds: maybe_number(one, "seconds") }))?,
        range: whole(recipe, "range"),
        end: maybe_number(recipe, "end"),
        empty: maybe(recipe, "empty"),
        clip: match recipe.get("clip").and_then(Json::list) {
            Some([low, high]) => Some((as_number(low), as_number(high))),
            _ => None,
        },
        tone: maybe(recipe, "tone"),
    })
}

fn part(recipe: &Json) -> Made<Part<String>> {
    let tone = maybe(recipe, "tone");
    Ok(match text(recipe, "make")?.as_str() {
        "Row" => Row {
            parts: each(recipe.get("parts"), piece)?,
            colour: maybe(recipe, "colour"),
            tone,
            mark: maybe(recipe, "mark"),
            mono: truth(recipe, "mono"),
            wrap: truth(recipe, "wrap"),
        }
        .into(),
        "Pairs" => Pairs { pairs: each(recipe.get("pairs"), pair)?, tone }.into(),
        "Stat" => Stat { label: text(recipe, "label")?, value: value(recipe.get("value").unwrap_or(&Json::Null))?, tone }.into(),
        "Progress" => Progress { label: text(recipe, "label")?, fraction: maybe_number(recipe, "fraction"), text: maybe(recipe, "text"), tone }.into(),
        "Notice" => Notice { text: text(recipe, "text")?, tone }.into(),
        "Table" => table(recipe)?.into(),
        "Section" => Section { title: text(recipe, "title")?, parts: each(recipe.get("parts"), part)?, folded: truth(recipe, "folded"), tone }.into(),
        "Chart" => chart(recipe)?.into(),
        "Chips" => {
            let choice = |one: &Json| Ok(Choice { id: text(one, "id")?, text: text(one, "text")?, count: maybe_number(one, "count") });
            Chips { choices: each(recipe.get("choices"), choice)?, chosen: maybe(recipe, "chosen"), action: maybe(recipe, "action"), tone }.into()
        }
        "Input" => {
            let (id, button, action) = (text(recipe, "id")?, text(recipe, "button")?, text(recipe, "action")?);
            Input { id, button, action, placeholder: maybe(recipe, "placeholder"), value: maybe(recipe, "value"), tone }.into()
        }
        "Error" => return Err(error(recipe)),
        _ => return Err(lacks(recipe, "a known part")),
    })
}

fn shape(recipe: &Json) -> Made<Option<Shape>> {
    let [colour, tone, background] = ["colour", "tone", "background"].map(|name| maybe(recipe, name));
    let place = |name| number(recipe, name);
    // What a case leaves out is the kit's own.
    let thickness = |own| whole(recipe, "thickness").unwrap_or(own);
    let size = |own| maybe_number(recipe, "size").unwrap_or(own);
    Ok(Some(match text(recipe, "make")?.as_str() {
        "Outline" => {
            let plain = Outline::new(place("x")?, place("y")?, place("width")?, place("height")?);
            Outline { tone, colour, thickness: thickness(plain.thickness), ..plain }.into()
        }
        "Label" => {
            let plain = Label::new(place("x")?, place("y")?, text(recipe, "text")?);
            let (style, anchor) = (maybe(recipe, "style").unwrap_or(plain.style), maybe(recipe, "anchor").unwrap_or(plain.anchor));
            Label {
                x: plain.x,
                y: plain.y,
                text: plain.text,
                tone,
                strength: whole(recipe, "strength"),
                mark: maybe(recipe, "mark"),
                style,
                size: size(plain.size),
                anchor,
                colour,
                background,
            }
            .into()
        }
        "Line" => {
            let plain = Line::new(place("x1")?, place("y1")?, place("x2")?, place("y2")?);
            Line { tone, colour, thickness: thickness(plain.thickness), ..plain }.into()
        }
        "Box" => {
            let plain = Frame::new(place("x")?, place("y")?, place("width")?, place("height")?);
            Frame { colour: colour.unwrap_or(plain.colour.clone()), ..plain }.into()
        }
        "Text" => {
            let plain = Text::new(place("x")?, place("y")?, text(recipe, "text")?);
            Text { colour: colour.unwrap_or(plain.colour.clone()), size: size(plain.size), right: truth(recipe, "right"), background, ..plain }.into()
        }
        _ => return Ok(None),
    }))
}

fn drawn(recipe: &Json) -> Made<Drawn<String>> {
    match recipe.get("make").and_then(Json::text) {
        Some("When") => {
            let groups = recipe.get("groups").and_then(Json::object).ok_or_else(|| lacks(recipe, "groups"))?;
            let groups = groups.iter().map(|(name, shown)| (name.to_owned(), shown.truth().unwrap_or(false))).collect();
            Ok(Drawn::When(When { items: each(recipe.get("items"), drawn)?, groups }))
        }
        Some("Explains") => {
            let about = |one: &Json| match one.list() {
                Some([reader, part, code]) => Ok(About::all(reader.text().unwrap_or_default(), part.text().unwrap_or_default(), code.text().unwrap_or_default())),
                _ => Unread::from_json(one).map(|unread| About::from(&unread)).ok_or_else(|| lacks(one, "a field")),
            };
            Ok(Drawn::explains(part(recipe.get("item").unwrap_or(&Json::Null))?, each(recipe.get("of"), about)?))
        }
        _ => match shape(recipe)? {
            Some(shape) => Ok(shape.into()),
            None => part(recipe).map(Drawn::Part),
        },
    }
}
