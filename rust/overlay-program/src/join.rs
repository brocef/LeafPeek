//! The small file that leads the browser on to the address with the one-time code.

use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;
use link::page_link::write_private;
use types::Json;

/// An address that is handed to the system can appear in a log and in the list of running programs; this file's own address holds no code, and only the player can
/// read the file.
pub struct JoinFile {
    files: Arc<dyn Files>,
    file: PathBuf,
    /// One may be left from an overlay that was stopped by force.
    there: bool,
}

impl JoinFile {
    pub fn new(files: Arc<dyn Files>, file: &Path) -> Self {
        Self { files, file: file.to_path_buf(), there: true }
    }

    pub fn write(&mut self, address: &str) -> std::io::Result<()> {
        let there = Json::from(address).written().replace('<', "\\u003c"); // so that nothing in it can end the script
        let page = format!(
            "<!doctype html>\n<meta charset=\"utf-8\">\n<meta name=\"referrer\" content=\"no-referrer\">\n<title>LeafPeek</title>\n\
             <script>location.replace({there})</script>\n"
        );
        write_private(&*self.files, &self.file, page.as_bytes())?;
        self.there = true;
        Ok(())
    }

    /// Deletes it, and what an overlay that was stopped while writing left. Called again before each drawing until it works: on Windows a program that reads the file
    /// keeps it for a moment. At the end it is tried once. A file that stays then does no harm: only the program that made its code takes it, and that has ended. The
    /// next start deletes the file.
    pub fn drop(&mut self) {
        if !self.there {
            return;
        }
        let begins = format!(".{}.", self.file.file_name().unwrap_or_default().to_string_lossy());
        let left = |path: &PathBuf| {
            let name = path.file_name().unwrap_or_default().to_string_lossy();
            name.strip_prefix(&begins).is_some_and(|rest| rest.ends_with(".tmp"))
        };
        // Where the folder cannot be listed, only the file itself goes now. What was left beside it holds the code of an overlay that has ended, and waits for the next start
        let beside = self.file.parent().and_then(|folder| self.files.list(folder).ok()).unwrap_or_default();
        let gone = |path: &Path| self.files.remove(path).map_or_else(|error| files::meant(&error) == ErrorKind::NotFound, |()| true);
        self.there = !(gone(&self.file) && beside.iter().filter(|path| left(path)).all(|path| gone(path)));
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use files::Memory;

    use super::*;

    #[test]
    fn the_file_with_the_code_leads_on_and_goes() {
        let files: Arc<dyn Files> = Arc::new(Memory::new(|| 0.0));
        let folder = Path::new("/a folder/é");
        let file = folder.join("overlay-join.html");
        files.make_folders(folder).unwrap();
        files.write(&folder.join(".overlay-join.html.12.tmp"), b"left").unwrap();
        files.write(&folder.join("overlay-page.json"), b"{}").unwrap();
        let mut join = JoinFile::new(files.clone(), &file);
        join.drop();
        assert_eq!(files.list(folder).unwrap(), [folder.join("overlay-page.json")]);
        join.write("https://example.org/#/overlay/a</script>").unwrap();
        let page = String::from_utf8(files.read(&file).unwrap()).unwrap();
        assert!(page.ends_with("<script>location.replace(\"https://example.org/#/overlay/a\\u003c/script>\")</script>\n"), "{page}");
        join.drop();
        assert!(!files.exists(&file));
    }
}
