//! A plugin for tests and tools alone, which shows everything that LeafPeek reads, from every picture. With it they look at what the host tells such a plugin, and do with its drawings:
//! LeafPeek's own one of this kind, the Debugger, is written in TypeScript and not in this program.
//!
//! It remembers nothing. So what it draws says what it was told last, and nothing else.

use std::path::{Path, PathBuf};

use files::{Files, Memory};
use host::given::Log;
use host::plugins::{Manifest, find};
use plugin::parts::{Label, Outline};
use plugin::protocol::{Area, Now, State};
use plugin::{Drawn, Failure, Kit, Plugin};
use types::Json;

pub const NAME: &str = "shows_everything";
pub const MANIFEST: &str = "title: Shows Everything\ncommand: [python, shows_everything.py]\nreads: all\nevery_picture: true\non: false\n";
/// Letters of a value that are shown.
const LONGEST: usize = 200;

#[derive(Default)]
pub struct ShowsEverything;

/// Its manifest as the host finds it in a folder, as one of LeafPeek's own.
pub fn manifest(log: &Log) -> Result<Manifest, String> {
    let (files, folder) = (Memory::new(|| 0.0), PathBuf::from("/made"));
    let its = folder.join(NAME);
    files.make_folders(&its).and_then(|()| files.write(&its.join("plugin.yaml"), MANIFEST.as_bytes())).map_err(|error| error.to_string())?;
    let found = find(&files, &[folder], Path::new("python"), log).pop().ok_or("its manifest is not taken")?;
    Ok(Manifest { own: true, ..found })
}

/// Every object in a value that says its place in the window, such as a row of a shop.
fn placed<'a>(value: &'a Json, found: &mut Vec<(&'a Json, [f64; 4])>) {
    match value {
        Json::Object(fields) => {
            let place = fields.get("place").and_then(Json::list).map(|place| place.iter().filter_map(Json::number).collect::<Vec<_>>());
            if let Some(Ok(place)) = place.map(TryInto::try_into) {
                found.push((value, place));
            }
            fields.iter().for_each(|(_, inside)| placed(inside, found));
        }
        Json::List(values) => values.iter().for_each(|inside| placed(inside, found)),
        _ => {}
    }
}

/// An outline at each thing in this value that has a place, with its name.
fn things(area: &Area, value: &Json) -> Vec<Drawn<()>> {
    let (mut found, scale) = (Vec::new(), area.scale as f64);
    placed(value, &mut found);
    let one = |(thing, [x, y, width, height]): (&Json, [f64; 4])| {
        let (x, y) = (area.x + x * scale, area.y + y * scale);
        let name = thing.get("name").and_then(Json::text).filter(|name| !name.is_empty()).map(|name| Label::new(x, y, name).into());
        std::iter::once(Outline::new(x, y, width * scale, height * scale).into()).chain(name)
    };
    found.into_iter().flat_map(one).collect()
}

impl Plugin for ShowsEverything {
    type Action = ();

    /// Each area and what stands in it, and at the left each value as it was told. Only shapes: a panel is for what goes by looks.
    fn draw(&mut self, state: &State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        let mut found: Vec<Drawn<()>> = state.areas.iter().map(|(_, area)| Outline::new(area.x, area.y, area.width, area.height).into()).collect();
        for (line, (name, one)) in (0..).zip(state.values.iter()) {
            found.extend(state.areas.get(name).into_iter().flat_map(|area| things(area, &one.value)));
            let text: String = format!("{name} {}", one.value.written()).chars().take(LONGEST).collect();
            found.push(Label::new(0, 12 * line, text).into());
        }
        Ok(found)
    }

    fn draw_now(&mut self, now: &Now, kit: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        self.draw(now.to_show(), kit)
    }
}
