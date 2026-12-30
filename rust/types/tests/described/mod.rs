//! The description of what can be drawn, as the tests read it: `elements.json`, and where in a drawing each of its elements stands.

#![allow(dead_code)] // each test program uses its part of it

use leafpeek_types::{Json, Object};

/// One step into a JSON value.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Step {
    Key(String),
    At(usize),
}

pub type Path = Vec<Step>;

pub struct Description(pub Json);

/// Where an element of the description stands in a drawing.
#[derive(Debug, Clone)]
pub struct Found {
    /// Its group and name, such as "parts.row" or "objects.value".
    pub element: String,
    pub path: Path,
}

pub fn read(file: &str) -> Json {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join(file);
    let text = std::fs::read_to_string(&path).unwrap_or_else(|error| panic!("{}: {error}", path.display()));
    Json::parse(&text).unwrap_or_else(|why| panic!("{}: {why}", path.display()))
}

pub fn text<'a>(entry: &'a Json, name: &str) -> &'a str {
    entry.get(name).and_then(Json::text).unwrap_or_default()
}

pub fn at<'a>(mut whole: &'a Json, path: &[Step]) -> &'a Json {
    for step in path {
        whole = match step {
            Step::Key(name) => whole.get(name).unwrap_or(&Json::Null),
            Step::At(number) => whole.list().and_then(|all| all.get(*number)).unwrap_or(&Json::Null),
        };
    }
    whole
}

/// The same value with another one at this place, or without that field.
pub fn with(whole: &Json, path: &[Step], new: Option<&Json>) -> Json {
    let Some((step, rest)) = path.split_first() else { return new.cloned().unwrap_or(Json::Null) };
    match (step, whole) {
        (Step::Key(name), Json::Object(fields)) => {
            let mut fields = fields.clone();
            if rest.is_empty() && new.is_none() {
                fields.remove(name);
            } else {
                let inner = with(fields.get(name).unwrap_or(&Json::Null), rest, new);
                fields.set(name.as_str(), inner);
            }
            fields.into()
        }
        (Step::At(number), Json::List(all)) => all.iter().enumerate().map(|(at, one)| if at == *number { with(one, rest, new) } else { one.clone() }).collect(),
        _ => whole.clone(),
    }
}

pub fn under(path: &[Step], name: &str) -> Path {
    [path, &[Step::Key(name.to_owned())]].concat()
}

fn inside(path: &[Step], number: usize) -> Path {
    [path, &[Step::At(number)]].concat()
}

impl Description {
    pub fn read() -> Self {
        Self(read("src/ui/elements.json"))
    }

    fn group(&self, group: &str) -> impl Iterator<Item = (&str, &Json)> {
        let found = group.split('.').try_fold(&self.0, |inner, name| inner.get(name));
        found.and_then(Json::object).into_iter().flat_map(Object::iter)
    }

    /// An element by its group and name.
    pub fn element(&self, name: &str) -> &Json {
        name.split('.').try_fold(&self.0, |inner, name| inner.get(name)).unwrap_or_else(|| panic!("elements.json has no {name}"))
    }

    /// Every element that a drawing can have, by its group and name.
    pub fn elements(&self) -> Vec<String> {
        let groups = ["parts", "objects", "shapes", "old.parts", "old.shapes"];
        groups.iter().flat_map(|group| self.group(group).map(move |(name, _)| format!("{group}.{name}"))).collect()
    }

    /// Those that a plugin may give it.
    pub fn fields(&self, element: &str) -> impl Iterator<Item = (&str, &Json)> + use<'_> {
        let of_the_core = |field: &Json| field.get("from_the_core").is_some();
        self.element(element).get("fields").and_then(Json::object).into_iter().flat_map(Object::iter).filter(move |(_, field)| !of_the_core(field))
    }

    pub fn words(&self, list: &str) -> impl Iterator<Item = &str> {
        self.group("words").find(|(name, _)| *name == list).and_then(|(_, list)| list.get("words")?.object()).into_iter().flat_map(Object::names)
    }

    /// A limit of a field: a number, or the name of one.
    pub fn limit(&self, field: &Json, name: &str) -> Option<Json> {
        let said = field.get(name)?;
        match said.text() {
            None => Some(said.clone()),
            Some("version") => self.0.get("version").cloned(),
            Some(name) => Some(self.element(&format!("limits.{name}")).get("is").cloned().unwrap_or(Json::Null)),
        }
    }

    /// Every element in a plugin's message, at every depth.
    pub fn found_in(&self, message: &Json) -> Vec<Found> {
        let mut found = Vec::new();
        for list in ["shapes", "panel", "web_panel", "overview"] {
            let kind = if list == "shapes" { "shape" } else { "part" };
            self.look(message, &under(&[], list), kind, true, &mut found);
        }
        found
    }

    /// Looks at a value that holds this, or a list of it.
    fn look(&self, message: &Json, path: &[Step], kind: &str, list: bool, found: &mut Vec<Found>) {
        let here = at(message, path);
        if list {
            (0..here.list().map_or(0, <[Json]>::len)).for_each(|number| self.look(message, &inside(path, number), kind, false, found));
            return;
        }
        let known = |name: String| name.split('.').try_fold(&self.0, |inner, name| inner.get(name)).is_some().then_some(name);
        let element = match kind {
            "part" if here.get("type").is_none() => Some("old.parts.row_without_type".to_owned()),
            "part" => known(format!("parts.{}", text(here, "type"))),
            "shape" => known(format!("shapes.{}", text(here, "shape"))).or_else(|| known(format!("old.shapes.{}", text(here, "shape")))),
            "value" | "cell" => Some("objects.value".to_owned()),
            name => known(format!("objects.{name}")),
        };
        let Some(element) = element.filter(|_| here.object().is_some() || here.list().is_some() && self.0.get("objects").is_some_and(|all| all.get(kind).is_some())) else {
            return;
        };
        let either: Vec<&str> = self.element(&element).get("either").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).collect();
        // Of several forms it is the one whose name stands there, as the panel that is followed; else the one that has most of the fields: that with a button, and
        // the row of a shop; and of two alike the one that lacks fewer
        let has = |name: &&&str| {
            let fields: Vec<(&str, &Json)> = self.fields(&format!("objects.{name}")).collect();
            let many = |is: &dyn Fn(&(&str, &Json)) -> bool| fields.iter().filter(|one| is(one)).count();
            let named = many(&|(name, field)| text(field, "holds") == "exactly" && text(here, name) == text(field, "of"));
            let lacks = many(&|(name, field)| field.get("needed").is_some() && here.get(name).is_none());
            (named, many(&|(name, _)| here.get(name).is_some()), std::cmp::Reverse(lacks))
        };
        if let Some(one) = either.iter().rev().max_by_key(has) {
            found.push(Found { element: element.clone(), path: path.to_vec() });
            self.look(message, path, one, false, found);
            return;
        }
        for (name, field) in self.fields(&element).filter(|(name, _)| here.get(name).is_some()) {
            match text(field, "holds") {
                holds @ ("value" | "cell") => self.look(message, &under(path, name), holds, false, found),
                holds @ ("list" | "object") => self.look(message, &under(path, name), text(field, "of"), holds == "list", found),
                _ => {}
            }
        }
        found.push(Found { element, path: path.to_vec() });
    }

    /// The least that this element can be: its needed fields alone.
    pub fn least(&self, element: &str) -> Json {
        let (group, name) = element.rsplit_once('.').unwrap_or_default();
        let entry = self.element(element);
        if let Some(first) = entry.get("either").and_then(Json::list).and_then(|all| all.first()?.text()) {
            return self.least(&format!("{group}.{first}"));
        }
        if let Some(numbers) = entry.get("numbers").and_then(Json::list) {
            return numbers.iter().map(|_| Json::Whole(1)).collect();
        }
        let kind = match group {
            "parts" => Some("type"),
            "shapes" | "old.shapes" => Some("shape"),
            _ => None,
        };
        let needed = self.fields(element).filter(|(_, field)| field.get("needed").is_some()).map(|(name, field)| (name.to_owned(), self.good(field)));
        kind.map(|kind| (kind.to_owned(), name.into())).into_iter().chain(needed).collect::<Object>().into()
    }

    /// Something that this field can hold.
    pub fn good(&self, field: &Json) -> Json {
        self.good_of(field, text(field, "holds"))
    }

    fn good_of(&self, field: &Json, holds: &str) -> Json {
        let of = text(field, "of");
        match holds {
            "truth" => true.into(),
            "number" | "whole" | "place" | "item" => self.limit(field, "least").unwrap_or(Json::Whole(1)),
            "word" => self.words(of).next().unwrap_or_default().into(),
            "exactly" => of.into(),
            "colour" => "#123456".into(),
            "list" => {
                let one = if self.0.get("objects").is_some_and(|all| all.get(of).is_some()) { self.least(&format!("objects.{of}")) } else { self.good_of(&Json::Null, of) };
                let many = self.limit(field, "least").and_then(|least| least.whole()).unwrap_or(1).max(1);
                (0..many).map(|_| one.clone()).collect()
            }
            "numbers" => (0..field.get("count").and_then(Json::whole).unwrap_or_default()).map(|_| Json::Whole(1)).collect(),
            "object" => self.least(&format!("objects.{of}")),
            "part" => self.least("parts.notice"),
            "groups" => Object::new().with("one", true).into(),
            _ => "x".into(), // a text, an id, a value, a cell
        }
    }
}
