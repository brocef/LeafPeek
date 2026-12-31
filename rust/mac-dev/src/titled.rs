//! The title of the game's window, for developers' commands such as `leafpeek doctor`. The finder of the package `mac` reads no titles, since the players'
//! overlay holds that package. The finder here asks that one, and then macOS for the title of the one window that it found. No other window's title is read.
//!
//! macOS gives titles only to a program that may take pictures of the screen.

use std::io;

use system::{GameWindow, WindowFinder};

/// `plain` finds the window, and `title` tells its title by its number.
pub struct Titled<F, T> {
    pub plain: F,
    pub title: T,
}

impl<F, T: Fn(u64) -> Option<String>> Titled<F, T> {
    fn with_title(&self, window: GameWindow) -> GameWindow {
        GameWindow { title: (self.title)(window.id).unwrap_or_default(), ..window }
    }
}

impl<F: WindowFinder, T: Fn(u64) -> Option<String> + Send + Sync> WindowFinder for Titled<F, T> {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        Ok(self.plain.find_game_window()?.map(|window| self.with_title(window)))
    }

    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
        Ok(self.plain.refresh(window)?.map(|window| self.with_title(window)))
    }

    fn backing_scale(&self, window: &GameWindow) -> Option<f64> {
        self.plain.backing_scale(window)
    }
}

#[cfg(target_os = "macos")]
pub use here::finder;

#[cfg(target_os = "macos")]
mod here {
    use mac::MacWindowFinder;
    use objc2::rc::autoreleasepool;
    use objc2::runtime::AnyObject;
    use objc2_core_foundation::{CFArray, CFDictionary};
    use objc2_core_graphics::{CGWindowID, CGWindowListCreateDescriptionFromArray, kCGWindowName};
    use objc2_foundation::{NSDictionary, NSString};

    use super::Titled;

    /// The real one.
    pub fn finder() -> Titled<MacWindowFinder, fn(u64) -> Option<String>> {
        Titled { plain: MacWindowFinder, title }
    }

    /// The title of the window with this number; None when it is gone, or when macOS does not tell.
    fn title(id: u64) -> Option<String> {
        let id = CGWindowID::try_from(id).ok()?;
        autoreleasepool(|_| {
            let numbers = [id as usize as *const std::ffi::c_void];
            // SAFETY: the array holds the window's number itself in place of an address, as the next function wants it. Without callbacks (None) the array never
            // follows it. `numbers` has one value, and it is copied before the call is over.
            let array = unsafe { CFArray::new(None, numbers.as_ptr().cast_mut().cast(), 1, std::ptr::null()) }?;
            // SAFETY: an array of window numbers, made as described above.
            let list = unsafe { CGWindowListCreateDescriptionFromArray(Some(&array)) }?;
            // SAFETY: the function says that it gives an array of dictionaries, which stay as long as the array.
            let list: &CFArray<CFDictionary> = unsafe { list.cast_unchecked() };
            let entry = list.iter().next()?;
            // SAFETY: Apple guarantees that each CFDictionary is an NSDictionary. The keys of these are texts; the value's kind is asked for before it is used.
            let entry = unsafe { &*std::ptr::from_ref(&*entry).cast::<NSDictionary<NSString, AnyObject>>() };
            // SAFETY: a constant of Core Graphics, set before the program starts and never changed; and each CFString is an NSString.
            let name = unsafe { &*std::ptr::from_ref(kCGWindowName).cast::<NSString>() };
            Some(entry.objectForKey(name)?.downcast::<NSString>().ok()?.to_string())
        })
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn a_window_that_does_not_exist_has_no_title() {
            assert_eq!((title(u64::from(u32::MAX)), title(u64::MAX)), (None, None));
        }
    }
}

#[cfg(test)]
mod tests {
    use std::sync::Mutex;

    use mac::choose::{WindowInfo, choose, window_from_info};
    use system::Rect;

    use super::*;

    /// A made-up list of windows.
    struct Listed(Vec<WindowInfo>);

    impl WindowFinder for Listed {
        fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
            Ok(choose(&self.0))
        }

        fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
            Ok(self.0.iter().filter_map(window_from_info).find(|one| one.id == window.id))
        }

        fn backing_scale(&self, _window: &GameWindow) -> Option<f64> {
            Some(2.0)
        }
    }

    fn info(number: i64, owner: &str, width: f64) -> WindowInfo {
        let bounds = Some(Rect { x: 0.0, y: 0.0, width, height: 768.0 });
        WindowInfo { number: Some(number), owner: Some(owner.to_owned()), bounds, ..WindowInfo::default() }
    }

    #[test]
    fn only_the_game_s_window_is_asked_for_its_title() -> io::Result<()> {
        let asked = Mutex::new(Vec::new());
        let title = |id| {
            asked.lock().ok()?.push(id);
            (id == 3).then(|| "MapleStory".to_owned())
        };
        let finder = Titled { plain: Listed(vec![info(1, "Chat", 2000.0), info(2, "MapleStory", 1024.0), info(3, "MapleStory", 1366.0)]), title };
        let found = finder.find_game_window()?;
        assert_eq!(found.as_ref().map(|window| (window.id, window.title.as_str())), Some((3, "MapleStory")));
        let again = found.as_ref().map(|window| finder.refresh(window)).transpose()?.flatten();
        assert_eq!(again, found);
        assert_eq!(found.and_then(|window| finder.backing_scale(&window)), Some(2.0));
        assert_eq!(asked.lock().map(|asked| asked.clone()).ok(), Some(vec![3, 3]));
        Ok(())
    }

    #[test]
    fn without_the_game_no_window_is_asked_for_its_title() -> io::Result<()> {
        let title = |id| -> Option<String> { unreachable!("window {id} was asked for its title") };
        let finder = Titled { plain: Listed(vec![info(1, "Chat", 2000.0)]), title };
        assert_eq!(finder.find_game_window()?, None);
        let gone = window_from_info(&info(9, "MapleStory", 1366.0)).ok_or(io::ErrorKind::NotFound)?;
        assert_eq!(finder.refresh(&gone)?, None);
        Ok(())
    }
}
