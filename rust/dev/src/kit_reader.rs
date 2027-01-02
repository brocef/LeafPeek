//! `leafpeek-dev kit-reader`: the files of one plugin as LeafPeek's reader has them in a web page (`web::shut_in::own_files`), for a test of the plugin kit that plays what lies between the two
//! (`web/plugin-kit/test/database-orders.test.ts`).
//!
//! Each question is a text and bytes: how many bytes the text has and how many follow it, in four bytes each with the lowest first, then the text and the bytes. An answer has the same form.

use std::io::{ErrorKind, Read, Write};
use std::path::Path;
use std::sync::Arc;

use files::{Files, Memory};
use host::plugins::room::Room;
use types::{Json, Object};
use web::shut_in::own_files::Folder;

pub const HELP: &str = "leafpeek-dev kit-reader
    Answers what the plugin kit wants of a plugin's files as LeafPeek's reader does. rust/dev/src/kit_reader.rs has the form of the questions.";

const TOP: &str = "/leafpeek-data";

struct Reader {
    files: Arc<Memory>,
    /// The plugin's run that goes on now.
    run: Folder,
}

impl Reader {
    fn new() -> Self {
        let files = Arc::new(Memory::new(|| 0.0));
        let run = Self::begin(&files);
        Self { files, run }
    }

    /// A plugin from a file: 5,000,000 bytes for its database and its small files together.
    fn begin(files: &Arc<Memory>) -> Folder {
        Folder::new(files.clone(), Path::new(TOP).join("loaded/one"), Arc::new(Room::new(files.clone(), Path::new(TOP))))
    }

    /// What the plugin wants. Or what the test does by `test`: another `run` of the plugin, or a file that somebody else writes, touches, removes or looks at.
    fn answer(&mut self, text: &[u8], bytes: &[u8]) -> Result<(String, Vec<u8>), String> {
        let wanted = Json::parse_bytes(text).map_err(|why| format!("{why:?}"))?;
        let Some(test) = wanted.get("test").and_then(Json::text) else {
            let came = self.run.does(text, bytes);
            let read = came.read.and_then(|(path, _)| self.files.read(&path).ok()).unwrap_or_default();
            return Ok((came.told.written(), read));
        };
        let path = self.run.path.join(wanted.get("name").and_then(Json::text).unwrap_or_default());
        let (mut told, mut read) = (Object::new(), Vec::new());
        let done = match test {
            "anew" => {
                *self = Self::new();
                Ok(())
            }
            "run" => {
                self.run = Self::begin(&self.files);
                Ok(())
            }
            "write" => self.files.make_folders(&self.run.path).and_then(|()| self.files.write(&path, bytes)),
            "remove" => self.files.remove(&path),
            // The same bytes, and yet another file. In one step, whatever the plugin has on its way
            "touch" => self.files.read(&path).and_then(|bytes| self.files.write(&path, b"").and_then(|()| self.files.write(&path, &bytes))),
            "look" => {
                told.set("there", self.files.is_file(&path));
                if self.files.is_file(&path) { self.files.read(&path).map(|bytes| read = bytes) } else { Ok(()) }
            }
            _ => return Err(format!("there is no {test}")),
        };
        done.map_err(|error| error.to_string())?;
        Ok((Json::from(told).written(), read))
    }
}

struct Question {
    text: Vec<u8>,
    bytes: Vec<u8>,
}

/// None at the end of the input.
fn question(input: &mut impl Read) -> Result<Option<Question>, String> {
    let mut sizes = [[0; 4]; 2];
    match input.read_exact(sizes.as_flattened_mut()) {
        Err(error) if error.kind() == ErrorKind::UnexpectedEof => return Ok(None),
        read => read.map_err(|error| error.to_string())?,
    }
    let [mut text, mut bytes] = sizes.map(|size| vec![0; u32::from_le_bytes(size) as usize]);
    input.read_exact(&mut text).and_then(|()| input.read_exact(&mut bytes)).map_err(|error| error.to_string())?;
    Ok(Some(Question { text, bytes }))
}

/// Answers until the input ends.
pub fn run(mut input: impl Read, mut output: impl Write) -> Result<bool, String> {
    let mut reader = Reader::new();
    while let Some(Question { text, bytes }) = question(&mut input)? {
        let (told, read) = reader.answer(&text, &bytes)?;
        let sizes = [told.len(), read.len()].map(|size| u32::try_from(size).unwrap_or(u32::MAX).to_le_bytes());
        // On Windows a write here failed once, on 1 January 2027, and nobody could say which
        for (what, bytes) in [("the sizes", sizes.as_flattened()), ("the answer", told.as_bytes()), ("the file", &read)] {
            output.write_all(bytes).map_err(|error| format!("{what} of {} bytes could not be written: {error}", bytes.len()))?;
        }
        output.flush().map_err(|error| format!("an answer of {} and {} bytes could not be sent off: {error}", told.len(), read.len()))?;
    }
    Ok(true)
}
