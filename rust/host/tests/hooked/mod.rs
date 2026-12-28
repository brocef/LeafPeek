//! Files in memory of which a test hears each call, and can refuse it.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{About, Files, Memory};

/// Hears of a call, and can refuse it, before it is done.
pub type Hook = Box<dyn Fn(&'static str, &Path) -> io::Result<()> + Send + Sync>;

/// Files in memory with a hook for the calls that these tests are about.
pub struct Hooked {
    pub files: Arc<Memory>,
    pub hook: Hook,
}

impl std::fmt::Debug for Hooked {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        to.write_str("Hooked")
    }
}

/// Hands each of these on to the files in memory, after the hook has heard its name and its first path.
macro_rules! hooked {
    ($(fn $name:ident($path:ident: &Path $(, $argument:ident: $kind:ty)*) -> $gives:ty;)*) => {
        $(fn $name(&self, $path: &Path $(, $argument: $kind)*) -> $gives {
            (self.hook)(stringify!($name), $path)?;
            self.files.$name($path $(, $argument)*)
        })*
    };
}

impl Files for Hooked {
    hooked! {
        fn read(path: &Path) -> io::Result<Vec<u8>>;
        fn write(path: &Path, data: &[u8]) -> io::Result<()>;
        fn write_new_private(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> io::Result<()>;
        fn open(path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>>;
        fn append_line(path: &Path, line: &[u8]) -> io::Result<()>;
        fn replace(from: &Path, to: &Path) -> io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> io::Result<()>;
        fn remove(path: &Path) -> io::Result<()>;
        fn make_folders(path: &Path) -> io::Result<()>;
        fn make_folder(path: &Path) -> io::Result<()>;
        fn remove_folder(path: &Path) -> io::Result<()>;
        fn remove_all(path: &Path) -> io::Result<()>;
        fn list(path: &Path) -> io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> io::Result<()>;
        fn about(path: &Path) -> io::Result<About>;
    }
}
