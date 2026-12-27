//! Slow steps that remember their answers from one picture to the next. Much of what a reader looks at is the same as before, such as a shop's
//! rows. Such a step is worked out once for the pixels and other things it is given, and answered from the memory when they are exactly the same.
//!
//! The purpose is that of `leafpeek/engine/kept.py`, but the rule for how much is kept is a simpler one: Python counts the sizes of its own
//! objects, which Rust does not have. So a step can be worked out again where Python remembers it, or the other way round. The answers are the same.

use std::any::Any;
use std::cell::{Cell, RefCell};
use std::collections::VecDeque;
use std::rc::Rc;

use picture::{Pixels, View};
use types::Place;

use crate::panels::{Context, Fault};

/// What one memory may take, in bytes, as in Python.
const MOST_BYTES: usize = 10_000_000;
/// What one answer is taken to need besides the bytes that it is known by.
const ENTRY: usize = 600;

/// The answers of one stream of pictures. It belongs to one thread.
pub struct Kept {
    /// The one asked for last stands at the end.
    answers: RefCell<VecDeque<Answer>>,
    size: Cell<usize>,
    limit: usize,
}

struct Answer {
    step: &'static str,
    key: Vec<u8>,
    found: Rc<dyn Any>,
    /// The bytes that it is taken to need.
    size: usize,
}

/// Everything that an answer depends on, as bytes.
pub struct Key(Vec<u8>);

impl Key {
    pub fn pixels<const N: usize>(&mut self, pixels: View<N>) -> &mut Self {
        self.number(pixels.height()).number(pixels.width());
        for row in pixels.rows() {
            self.0.extend_from_slice(row.as_flattened());
        }
        self
    }

    pub fn number(&mut self, number: usize) -> &mut Self {
        self.0.extend_from_slice(&(number as u64).to_le_bytes());
        self
    }

    pub fn text(&mut self, text: &str) -> &mut Self {
        self.number(text.len()).0.extend_from_slice(text.as_bytes());
        self
    }
}

impl Default for Kept {
    fn default() -> Self {
        Self::with_limit(MOST_BYTES)
    }
}

impl Kept {
    pub fn with_limit(limit: usize) -> Self {
        Self { answers: RefCell::default(), size: Cell::new(0), limit }
    }

    fn known(&self, step: &'static str, key: &[u8]) -> Option<Rc<dyn Any>> {
        let mut answers = self.answers.borrow_mut();
        let at = answers.iter().rposition(|one| one.step == step && one.key == key)?;
        let answer = answers.remove(at)?;
        let found = answer.found.clone();
        answers.push_back(answer);
        Some(found)
    }

    /// `more`: the bytes that the answer needs besides its key's.
    fn keep(&self, step: &'static str, most: usize, key: Vec<u8>, found: Rc<dyn Any>, more: usize) {
        let size = ENTRY + key.len() + more;
        if size > self.limit {
            return;
        }
        let mut answers = self.answers.borrow_mut();
        let mut left = self.size.get();
        let mut its_own = answers.iter().filter(|one| one.step == step).count();
        while its_own >= most.max(1) || left + size > self.limit {
            // Too many of this step: its oldest goes. Too many bytes: the oldest of all.
            let at = if its_own >= most.max(1) { answers.iter().position(|one| one.step == step) } else { Some(0) };
            let Some(gone) = at.and_then(|at| answers.remove(at)) else { break };
            its_own -= usize::from(gone.step == step);
            left -= gone.size;
        }
        answers.push_back(Answer { step, key, found, size });
        self.size.set(left + size);
    }

    fn forget(&self, step: &'static str, key: &[u8]) {
        let mut answers = self.answers.borrow_mut();
        let at = answers.iter().position(|one| one.step == step && one.key == key);
        if let Some(gone) = at.and_then(|at| answers.remove(at)) {
            self.size.set(self.size.get() - gone.size);
        }
    }
}

/// The answer of `work`, from the memory when it was asked exactly this before. `step` names the step, and `most` is how many of its answers are
/// kept. `key` writes down everything that `work` depends on, but for whether the picture is a browser's and whose letters it has, which are added
/// here. `work` must use nothing else, above all not `context.whole`. A fault is not remembered.
pub fn answer<T: Clone + 'static>(context: &Context, step: &'static str, most: usize, key: impl FnOnce(&mut Key), work: impl FnOnce() -> Result<T, Fault>) -> Result<T, Fault> {
    let Some(kept) = context.kept else { return work() };
    let mut its = Key(Vec::new());
    its.number(usize::from(context.browser)).number(context.letters as usize);
    key(&mut its);
    if let Some(found) = kept.known(step, &its.0).and_then(|found| found.downcast_ref::<T>().cloned()) {
        return Ok(found);
    }
    let found = work()?;
    kept.keep(step, most, its.0, Rc::new(found.clone()), 0);
    Ok(found)
}

/// The answer of `search` for a place, from the memory as long as no channel of any of `pixels` there is more than `off` from what it was when it was last
/// searched: a browser's pictures of the same thing are a little off each other. So the answer can come from an earlier picture. It may say only why
/// something did not read, never what was read. Follows `while_alike`.
pub fn while_alike<T: Clone + 'static>(
    context: &Context,
    step: &'static str,
    most: usize,
    (x, y, width, height): Place,
    pixels: View,
    off: u8,
    search: impl FnOnce() -> Result<T, Fault>,
) -> Result<T, Fault> {
    let Some(kept) = context.kept else { return search() };
    let mut its = Key(Vec::new());
    its.number(usize::from(context.browser));
    [x, y, width, height].into_iter().for_each(|number| its.0.extend_from_slice(&number.to_le_bytes()));
    if let Some(held) = kept.known(step, &its.0)
        && let Some((before, found)) = held.downcast_ref::<(Pixels, T)>()
        && alike(before.view(), pixels, off)
    {
        return Ok(found.clone());
    }
    let found = search()?; // before the last answer is taken out: a fault leaves the memory as it was
    kept.forget(step, &its.0);
    kept.keep(step, most, its.0, Rc::new((pixels.copied(), found.clone())), 3 * pixels.height() * pixels.width());
    Ok(found)
}

fn alike(before: View, now: View, off: u8) -> bool {
    let near = |(one, other): (&[u8; 3], &[u8; 3])| one.iter().zip(other).all(|(one, other)| one.abs_diff(*other) <= off);
    (before.height(), before.width()) == (now.height(), now.width()) && before.rows().flatten().zip(now.rows().flatten()).all(near)
}

#[cfg(test)]
mod tests {
    use picture::{LetterSet, Pixels};

    use super::*;

    /// Asks for one step's answer about a number, and says whether it had to be worked out.
    fn asked(kept: &Kept, step: &'static str, about: usize, browser: bool) -> Result<bool, Fault> {
        let pixels = Pixels::new(1, 1, vec![[0; 3]]).ok_or(Fault("size"))?;
        let context = Context { browser, letters: LetterSet::Crossover, whole: pixels.view(), start: None, kept: Some(kept), pointer: &Cell::new(None) };
        let worked = Cell::new(false);
        let work = || {
            worked.set(true);
            Ok(about * 2)
        };
        let found = answer(&context, step, 2, |key| _ = key.number(about), work)?;
        assert_eq!(found, about * 2);
        Ok(worked.get())
    }

    #[test]
    fn an_answer_is_remembered_until_newer_ones_need_its_place() -> Result<(), Fault> {
        let kept = Kept::default();
        assert!(asked(&kept, "a", 1, false)? && asked(&kept, "a", 2, false)?);
        assert!(!asked(&kept, "a", 1, false)?);
        // Another step, and a browser's picture, have answers of their own.
        assert!(asked(&kept, "b", 1, false)? && asked(&kept, "b", 1, true)?);
        // The third of a step pushes out the one asked for longest ago, which is 2.
        assert!(asked(&kept, "a", 3, false)? && !asked(&kept, "a", 1, false)? && asked(&kept, "a", 2, false)?);
        Ok(())
    }

    #[test]
    fn the_memory_stays_below_its_limit_and_does_not_keep_a_fault() -> Result<(), Fault> {
        let kept = Kept::with_limit(2 * ENTRY + 100);
        assert!(asked(&kept, "a", 1, false)? && asked(&kept, "b", 1, false)? && asked(&kept, "c", 1, false)?);
        assert!(kept.size.get() <= kept.limit && kept.answers.borrow().len() == 2);
        assert!(!asked(&kept, "c", 1, false)? && asked(&kept, "a", 1, false)?);

        let pixels = Pixels::new(1, 1, vec![[0; 3]]).ok_or(Fault("size"))?;
        let context = Context { browser: false, letters: LetterSet::Crossover, whole: pixels.view(), start: None, kept: Some(&kept), pointer: &Cell::new(None) };
        assert_eq!(answer(&context, "d", 2, |_| (), || Err::<usize, _>(Fault("on purpose"))), Err(Fault("on purpose")));
        assert_eq!(answer(&context, "d", 2, |_| (), || Ok(5)), Ok(5));
        Ok(())
    }
    #[test]
    fn a_search_is_remembered_while_its_pixels_are_nearly_the_same() -> Result<(), Fault> {
        let kept = Kept::default();
        let worked = Cell::new(0);
        let asked = |place: i64, value: u8, fails: bool| {
            let pixels = Pixels::new(1, 2, vec![[0; 3], [9, value, 9]]).ok_or(Fault("size"))?;
            let context = Context { browser: false, letters: LetterSet::Crossover, whole: pixels.view(), start: None, kept: Some(&kept), pointer: &Cell::new(None) };
            let search = || {
                worked.set(worked.get() + 1);
                if fails { Err(Fault("on purpose")) } else { Ok(value) }
            };
            while_alike(&context, "a", 2, (place, 0, 2, 1), pixels.view(), 24, search)
        };
        // 24 off is near enough, and what was searched last is what is compared, not what was seen last.
        assert_eq!((asked(0, 100, false)?, asked(0, 124, false)?, asked(0, 76, false)?, worked.get()), (100, 100, 100, 1));
        assert_eq!((asked(0, 125, false)?, asked(0, 100, false)?, worked.get()), (125, 100, 3));
        // A fault leaves the last answer where it is.
        assert_eq!((asked(0, 200, true), asked(0, 101, false)?, worked.get()), (Err(Fault("on purpose")), 100, 4));
        // The third place pushes out the one asked for longest ago.
        assert_eq!((asked(1, 1, false)?, asked(0, 101, false)?, asked(2, 2, false)?, worked.get()), (1, 100, 2, 6));
        assert_eq!((asked(0, 101, false)?, asked(1, 3, false)?, worked.get()), (100, 3, 7));
        Ok(())
    }
}
