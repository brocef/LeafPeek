//! Joins what the packages `frames`, `engine` and `telling` offer to what the collector wants to be handed. Nothing here decides anything.

use std::path::Path;
use std::sync::Arc;

use engine::inputs::FrameInput;
use engine::view::KeptPicture;
use frames::clips;
use frames::recording::{Folder, single};
use picture::LetterSet;
use telling::readings_file::{Accepted, Kept as Told, counted, readings_file};
use types::{Json, ToJson, Value};

use super::tasks::Sort;
use super::{Clips, Hears, Kept, Pictures, Readings};
use crate::joining::Reader;

impl Clips for clips::Clips {
    fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> Result<String, String> {
        Ok(Self::capture_to(self, path, notes, told))
    }

    fn record_to(&self, path: &Path, notes: &str, longest: f64, told: Hears) -> Result<String, String> {
        Ok(Self::record_to(self, path, notes, longest, told))
    }

    fn stop_recording(&self) -> Result<bool, String> {
        Ok(Self::stop_recording(self))
    }

    fn pictures_from(&self) -> Option<String> {
        FrameInput::pictures_from(self)?.word().map(str::to_owned)
    }
}

/// The pictures of the host's engine, for reports. Whoever makes the engine of a host with a collector hands it this: `TaskCollector::read_from`.
pub struct OfEngine<I> {
    pub reader: Arc<Reader<I>>,
    pub tools: frames::Tools,
}

impl<I: FrameInput> Pictures for OfEngine<I> {
    fn kept(&self) -> Option<Box<dyn Kept>> {
        let picture = self.reader.engine.kept_picture()?;
        Some(Box::new(OfPicture { picture, tools: self.tools.clone() }))
    }

    fn newest_age(&self) -> Option<f64> {
        self.reader.engine.newest_picture_age()
    }
}

struct OfPicture {
    picture: Arc<KeptPicture>,
    tools: frames::Tools,
}

/// The values' names in the order in which the readers read them, which is Python's in the file. The engine keeps them in the order of the alphabet.
fn in_reading_order(names: &mut [&'static str]) {
    let at =
        |name: &str| reader::analysis::ALL.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).position(|value| *value == name).unwrap_or(usize::MAX);
    names.sort_by_key(|name| at(name));
}

fn in_view(value: Option<&Value>) -> Json {
    value.map_or(Json::Null, Value::to_json)
}

impl Kept for OfPicture {
    fn write(&self, folder: &Path, notes: &str) -> Result<(), String> {
        let KeptPicture { pixels, time, window, .. } = &*self.picture;
        single(&self.tools, folder, notes, Folder::Made, (pixels, *time, window)).map_err(|problem| problem.to_string())
    }

    fn readings(&self, about: &str, pictures: Sort, readers: &[String], plugins: &[(String, Json)]) -> Readings {
        let asked = Asked { about, pictures, readers, plugins, written: &(self.tools.local)().written, version: &self.tools.program.version };
        asked.of(&self.picture)
    }
}

/// What a report's `readings.json` says besides what was read.
pub struct Asked<'a> {
    pub about: &'a str,
    pub pictures: Sort,
    pub readers: &'a [String],
    pub plugins: &'a [(String, Json)],
    /// The present time (`Local::written`).
    pub written: &'a str,
    /// LeafPeek's version.
    pub version: &'a str,
}

impl Asked<'_> {
    pub fn of(&self, picture: &KeptPicture) -> Readings {
        let named = |from: &engine::learning::Readings| {
            let mut names: Vec<&'static str> = from.keys().copied().collect();
            in_reading_order(&mut names);
            names
        };
        let readings = named(&picture.readings).into_iter().filter_map(|name| picture.readings.get(name).map(|one| (name, in_view(one.value.as_ref()), one.reason)));
        let completed = named(&picture.completed).into_iter().filter_map(|name| picture.completed.get(name).map(|one| (name, in_view(one.value.as_ref()))));
        let accepted = picture.values.0.iter();
        let told = Told {
            time: picture.time,
            width: picture.pixels.width() as i64,
            height: picture.pixels.height() as i64,
            font_set: match picture.letters {
                LetterSet::Crossover => "crossover",
                LetterSet::Windows => "windows",
            },
            pictures_from: picture.pictures_from.and_then(system::System::word),
            pictures: self.pictures.word(),
            readings: readings.collect(),
            completed: completed.collect(),
            areas: picture.areas.clone(),
            accepted: accepted.map(|(name, one)| Accepted { name, value: in_view(one.value.as_ref()), read_at: one.read_at, visible: one.visible }).collect(),
        };
        let readers: Vec<&str> = self.readers.iter().map(String::as_str).collect();
        let plugins: Vec<(&str, Json)> = self.plugins.iter().map(|(name, said)| (name.as_str(), said.clone())).collect();
        let dump = readings_file(&told, self.about, &readers, self.written, self.version, &plugins);
        Readings { text: indented(&dump, 0) + "\n", counted: counted(&dump) }
    }
}

/// `json.dumps(…, ensure_ascii=False, indent=1)`
fn indented(json: &Json, depth: usize) -> String {
    let (above, inside) = (" ".repeat(depth), " ".repeat(depth + 1));
    match json {
        Json::List(list) if !list.is_empty() => {
            let entries: Vec<String> = list.iter().map(|one| inside.clone() + &indented(one, depth + 1)).collect();
            format!("[\n{}\n{above}]", entries.join(",\n"))
        }
        Json::Object(object) if !object.is_empty() => {
            let entry = |(name, value): (&str, &Json)| format!("{inside}{}: {}", Json::from(name).written_in_letters(), indented(value, depth + 1));
            format!("{{\n{}\n{above}}}", object.iter().map(entry).collect::<Vec<_>>().join(",\n"))
        }
        other => other.written_in_letters(),
    }
}

#[cfg(test)]
mod tests {
    use types::Object;

    use super::*;

    #[test]
    fn a_file_for_people_to_read_is_written_as_python_writes_it() {
        let names: Json = vec![Json::from("é"), Json::List(Vec::new()), Object::new().into(), vec![Json::from(1)].into()].into();
        let json = Json::from(Object::new().with("a", 1).with("b", Object::new().with("c", names).with("d", 0.5)));
        // json.dumps({"a": 1, "b": {"c": ["é", [], {}, [1]], "d": 0.5}}, ensure_ascii=False, indent=1)
        assert_eq!(indented(&json, 0), "{\n \"a\": 1,\n \"b\": {\n  \"c\": [\n   \"é\",\n   [],\n   {},\n   [\n    1\n   ]\n  ],\n  \"d\": 0.5\n }\n}");
    }
}
