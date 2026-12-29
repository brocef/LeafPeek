//! What waits to be written into a recording. Python has a `queue.SimpleQueue`; this one also tells when its reader has done all that it was given, and
//! holds only so many bytes of pictures, so that a slow disk cannot fill the memory.

use std::collections::VecDeque;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};

use engine::Observation;

/// Bytes of pictures that all recordings together let wait: 8 seconds of the largest windows (3840 x 2160, 5 pictures a second), about 35 of usual ones.
pub const MOST: u64 = 1 << 30;

fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// The memory that all recordings share for the pictures that wait.
pub struct Room {
    most: u64,
    taken: Mutex<Taken>,
}

#[derive(Default)]
struct Taken {
    bytes: u64,
    /// It was full, and is not half empty yet. Until then nothing more goes in, so that there is one long gap and not many short ones.
    full: bool,
}

impl Room {
    pub fn new(most: u64) -> Self {
        Self { most, taken: Mutex::default() }
    }

    /// Whether there is room for so many bytes; then they are taken.
    fn take(&self, bytes: u64) -> bool {
        let mut taken = locked(&self.taken);
        if taken.bytes <= self.most / 2 {
            taken.full = false;
        }
        // A picture that is larger than all of the room still goes in alone
        if !taken.full && taken.bytes > 0 && taken.bytes + bytes > self.most {
            taken.full = true;
        }
        if !taken.full {
            taken.bytes += bytes;
        }
        !taken.full
    }

    fn give_back(&self, bytes: u64) {
        locked(&self.taken).bytes -= bytes;
    }
}

/// Pictures that were left out one after the other.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Gap {
    /// The times of the first and the last of them.
    pub from: f64,
    pub to: f64,
    pub pictures: u64,
}

#[derive(Debug)]
pub enum Item {
    Seen(Arc<Observation>),
    LeftOut(Gap),
}

impl Item {
    pub fn time(&self) -> f64 {
        match self {
            Self::Seen(seen) => seen.time,
            Self::LeftOut(gap) => gap.from,
        }
    }
}

#[derive(Default)]
struct State {
    /// Each with the bytes that it takes of the room. None is the end of the recording.
    items: VecDeque<Option<(Item, u64)>>,
    /// The reader has nothing left to do, and waits for more.
    idle: bool,
    /// The reader takes nothing more.
    closed: bool,
    /// The reader has gone.
    ended: bool,
    /// The player asked for this recording; LeafPeek did not begin it by itself.
    asked_for: bool,
    /// Some picture was left out.
    left_out: bool,
}

pub struct Waiting {
    room: Arc<Room>,
    state: Mutex<State>,
    changed: Condvar,
}

impl Waiting {
    pub fn new(room: Arc<Room>) -> Self {
        Self { room, state: Mutex::default(), changed: Condvar::new() }
    }

    /// Puts it at the end, or leaves it out when it is a picture and there is no room. True for the first one that is left out.
    pub fn put(&self, seen: Arc<Observation>) -> bool {
        let bytes = seen.picture().map_or(0, |picture| 3 * picture.pixels.width() as u64 * picture.pixels.height() as u64);
        let mut state = locked(&self.state);
        if state.closed {
            return false; // nobody takes it any more
        }
        if bytes == 0 || self.room.take(bytes) {
            self.add(state, Some((Item::Seen(seen), bytes)));
            return false;
        }
        let first = !std::mem::replace(&mut state.left_out, true);
        if let Some(Some((Item::LeftOut(gap), _))) = state.items.back_mut() {
            (gap.to, gap.pictures) = (seen.time, gap.pictures + 1);
        } else {
            self.add(state, Some((Item::LeftOut(Gap { from: seen.time, to: seen.time, pictures: 1 }), 0)));
        }
        first
    }

    /// Says that these pictures are missing here, which never came. True when nothing was left out before.
    pub fn leave_out(&self, gap: Gap) -> bool {
        let mut state = locked(&self.state);
        let first = !std::mem::replace(&mut state.left_out, true);
        self.add(state, Some((Item::LeftOut(gap), 0)));
        first
    }

    /// Puts it at the end, and takes no room for it: for the seconds before the moment, which are in memory anyway.
    pub fn put_at_once(&self, seen: Arc<Observation>) {
        self.add(locked(&self.state), Some((Item::Seen(seen), 0)));
    }

    /// The recording ends here.
    pub fn finish(&self) {
        self.add(locked(&self.state), None);
    }

    fn add(&self, mut state: MutexGuard<'_, State>, item: Option<(Item, u64)>) {
        state.items.push_back(item);
        state.idle = false;
        self.changed.notify_all();
    }

    /// The next one, once it is there; None at the end.
    pub fn take(&self) -> Option<Item> {
        let mut state = locked(&self.state);
        loop {
            if let Some(item) = state.items.pop_front() {
                return item.map(|(item, bytes)| {
                    self.room.give_back(bytes);
                    item
                });
            }
            state.idle = true;
            self.changed.notify_all();
            state = self.changed.wait(state).unwrap_or_else(PoisonError::into_inner);
        }
    }

    pub fn ask_for(&self) {
        locked(&self.state).asked_for = true;
    }

    pub fn is_asked_for(&self) -> bool {
        locked(&self.state).asked_for
    }

    /// The reader takes nothing more, though it is not done yet. What still waits is let go, and its room is given back.
    pub fn let_go(&self) {
        self.empty(&mut locked(&self.state));
    }

    /// The reader has gone.
    pub fn end(&self) {
        let mut state = locked(&self.state);
        self.empty(&mut state);
        state.ended = true;
        self.changed.notify_all();
    }

    fn empty(&self, state: &mut State) {
        state.closed = true;
        let bytes = state.items.drain(..).flatten().map(|(_, bytes)| bytes).sum();
        self.room.give_back(bytes);
    }

    /// Waits until the reader has written all that it was given, or has gone.
    pub fn settle(&self) {
        let done = |state: &mut State| !(state.idle || state.ended);
        drop(self.changed.wait_while(locked(&self.state), done).unwrap_or_else(PoisonError::into_inner));
    }
}

/// A reader that broke never said that it ends.
impl Drop for Waiting {
    fn drop(&mut self) {
        self.end();
    }
}

#[cfg(test)]
mod tests {
    use engine::{Look, Picture};
    use picture::Pixels;
    use system::{GameWindow, Rect, Size};

    use super::*;

    #[test]
    fn a_full_room_takes_nothing_until_half_of_it_is_free() {
        let room = Room::new(100);
        assert_eq!([50, 50, 1].map(|bytes| room.take(bytes)), [true, true, false]);
        room.give_back(49);
        assert!(!room.take(1), "51 are left");
        room.give_back(1);
        assert!(room.take(50), "50 are left");
        let small = Room::new(10);
        assert_eq!([50, 1].map(|bytes| small.take(bytes)), [true, false], "a picture larger than the room goes in alone");
    }

    /// Else a recording that failed would keep its room for good.
    #[test]
    fn a_reader_that_goes_gives_back_the_room_of_what_still_waits() {
        let window = GameWindow {
            id: 7,
            owner: String::new(),
            title: String::new(),
            screen: Rect { x: 0.0, y: 0.0, width: 4.0, height: 3.0 },
            drawing: Size { width: 4, height: 3 },
            frame: None,
        };
        let look = Look::Picture(Picture { window, pixels: Arc::new(Pixels::by_rows(3, 4, |_, _| ())), again: false, parts: None, surface: None });
        let (seen, room) = (Arc::new(Observation { time: 1.0, look }), Arc::new(Room::new(1000)));
        let waiting = Waiting::new(room.clone());
        waiting.put(seen.clone());
        waiting.put(seen.clone());
        assert_eq!(locked(&room.taken).bytes, 72);
        waiting.end();
        waiting.put(seen.clone()); // nobody would take it
        assert_eq!(locked(&room.taken).bytes, 0);
        let broken = Waiting::new(room.clone());
        broken.put(seen);
        drop(broken);
        assert_eq!(locked(&room.taken).bytes, 0);
    }
}
