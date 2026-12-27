//! Slow steps that remember their answers from one picture to the next. Much of what a reader looks at is the same as before, such as a shop's
//! rows. Such a step is worked out once for the pixels and other things it is given, and answered from the memory when they are exactly the same.
//!
//! The purpose is that of `leafpeek/engine/kept.py`, but the rule for how much is kept is a simpler one: Python counts the sizes of its own
//! objects, which Rust does not have. So a step can be worked out again where Python remembers it, or the other way round. The answers are the same.

use std::any::Any;
use std::cell::{Cell, RefCell};
use std::collections::VecDeque;
use std::rc::Rc;

use picture::View;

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

    fn keep(&self, step: &'static str, most: usize, key: Vec<u8>, found: Rc<dyn Any>) {
        let size = ENTRY + key.len();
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
            left -= ENTRY + gone.key.len();
        }
        answers.push_back(Answer { step, key, found });
        self.size.set(left + size);
    }
}

/// The answer of `work`, from the memory when it was asked exactly this before. `step` names the step, and `most` is how many of its answers are
/// kept. `key` writes down everything that `work` depends on, but for whether the picture is a browser's and whose letters it has, which are added
/// here. `work` must use nothing else, above all not `context.whole`. A fault is not remembered.
pub fn answer<T: Clone + 'static>(
    context: &Context,
    step: &'static str,
    most: usize,
    key: impl FnOnce(&mut Key),
    work: impl FnOnce() -> Result<T, Fault>,
) -> Result<T, Fault> {
    let Some(kept) = context.kept else { return work() };
    let mut its = Key(Vec::new());
    its.number(usize::from(context.browser)).number(context.letters as usize);
    key(&mut its);
    if let Some(found) = kept.known(step, &its.0).and_then(|found| found.downcast_ref::<T>().cloned()) {
        return Ok(found);
    }
    let found = work()?;
    kept.keep(step, most, its.0, Rc::new(found.clone()));
    Ok(found)
}
