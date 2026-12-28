//! What is told when LeafPeek itself breaks off (a panic, where Python has an error that nobody expected): its place in the code, and never its own words. Those
//! can hold a piece of what was read from the game, such as a player's name, and what is told here reaches logs that players send to others.

use std::cell::RefCell;
use std::panic::{AssertUnwindSafe, Location, PanicHookInfo, catch_unwind};
use std::sync::{Once, PoisonError, RwLock};

/// Is given the place at which LeafPeek broke off.
pub type Say = Box<dyn Fn(&str) + Send + Sync>;

static SAY: RwLock<Option<Say>> = RwLock::new(None);

thread_local! {
    /// Where this thread broke off last.
    static LAST: RefCell<String> = const { RefCell::new(String::new()) };
}

/// `engine/src/engine.rs:320:9`: the file below `rust/`, its line and column.
pub fn place(at: &Location) -> String {
    format!("{}:{}:{}", short(at.file()), at.line(), at.column())
}

/// The file as it is named from `rust/`. Of a file of somebody else's package only the package and what is in it, since the whole path tells of the computer on
/// which LeafPeek was built.
fn short(file: &str) -> String {
    let file = file.replace('\\', "/");
    if !file.starts_with(['/', '.']) && !file.contains(':') {
        return file;
    }
    let inside = file.rfind("/src/").or_else(|| file.rfind('/')).unwrap_or(0);
    let start = file.get(..inside).and_then(|before| before.rfind('/')).map_or(0, |at| at + 1);
    file.get(start..).unwrap_or_default().to_owned()
}

/// Takes the program's hook once. Until somebody `hear`s, what the hook before it did is still done, so that a test still shows its own words.
fn listen() {
    static ONCE: Once = Once::new();
    ONCE.call_once(|| {
        let before = std::panic::take_hook();
        std::panic::set_hook(Box::new(move |fault: &PanicHookInfo| {
            let place = fault.location().map(place).unwrap_or_default();
            _ = LAST.try_with(|last| last.try_borrow_mut().map(|mut last| last.clone_from(&place)));
            match SAY.read().unwrap_or_else(PoisonError::into_inner).as_ref() {
                Some(say) => say(&place),
                None => before(fault),
            }
        }));
    });
}

/// From now on `say` is given the place of every break, on the thread that broke, also when somebody catches it. It must not break itself.
pub fn hear(say: impl Fn(&str) + Send + Sync + 'static) {
    listen();
    *SAY.write().unwrap_or_else(PoisonError::into_inner) = Some(Box::new(say));
}

/// Does something that may break off, as where Python catches every error. The error says where it broke: `it broke at engine/src/engine.rs:320:9`. In a browser
/// nothing can be caught, and the program ends.
pub fn caught<T>(work: impl FnOnce() -> T) -> Result<T, String> {
    listen();
    catch_unwind(AssertUnwindSafe(work)).map_err(|_| {
        let place = LAST.take();
        if place.is_empty() { "it broke off".to_owned() } else { format!("it broke at {place}") }
    })
}

#[cfg(test)]
#[allow(clippy::panic, clippy::unwrap_used)]
mod tests {
    use super::*;

    #[test]
    fn what_broke_is_told_by_its_place_and_without_its_words() {
        let line = line!() + 1;
        let why = caught(|| panic!("SomePlayer has 7 of them")).map(|()| 0).unwrap_err();
        assert!(why.starts_with(&format!("it broke at types/src/broke.rs:{line}:")) && !why.contains("Player"), "{why}");
        assert_eq!(caught(|| 7), Ok(7));
    }

    #[test]
    fn a_place_in_somebody_elses_package_names_no_folder_of_the_computer() {
        for (file, shown) in [
            ("/Users/one/.cargo/registry/src/index.crates.io-1/png-0.18.0/src/decoder/mod.rs", "png-0.18.0/src/decoder/mod.rs"),
            (r"C:\Users\one\.cargo\registry\src\index.crates.io-1\png-0.18.0\src\decoder.rs", "png-0.18.0/src/decoder.rs"),
            ("/rustc/abc/library/core/src/slice/index.rs", "core/src/slice/index.rs"),
            ("engine/src/engine.rs", "engine/src/engine.rs"),
        ] {
            assert_eq!(short(file), shown);
        }
    }
}
