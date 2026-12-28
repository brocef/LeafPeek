//! Works on many things at once and tells of each in their order.

use std::collections::BTreeMap;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::mpsc;

/// Does `work` for each of these, with so many worked on at once, and gives `tell` each one with its answer: in their order, and as soon as those before it are done.
pub fn each<T: Sync, R: Send>(all: &[T], at_once: usize, work: impl Fn(&T) -> R + Sync, mut tell: impl FnMut(&T, R)) {
    let (next, (send, done)) = (AtomicUsize::new(0), mpsc::channel());
    std::thread::scope(|scope| {
        for _ in 0..at_once.max(1) {
            let (send, next, work) = (send.clone(), &next, &work);
            scope.spawn(move || {
                while let Some((at, one)) = Some(next.fetch_add(1, Ordering::Relaxed)).and_then(|at| Some((at, all.get(at)?))) {
                    if send.send((at, work(one))).is_err() {
                        break;
                    }
                }
            });
        }
        drop(send);
        let (mut waiting, mut first) = (BTreeMap::new(), 0);
        for (at, answer) in done {
            waiting.insert(at, answer);
            while let Some(answer) = waiting.remove(&first) {
                all.get(first).into_iter().zip([answer]).for_each(|(one, answer)| tell(one, answer));
                first += 1;
            }
        }
    });
}

/// The answers, in the order of what was asked.
pub fn answers<T: Sync, R: Send>(all: &[T], at_once: usize, work: impl Fn(&T) -> R + Sync) -> Vec<R> {
    let mut found = Vec::with_capacity(all.len());
    each(all, at_once, work, |_, answer| found.push(answer));
    found
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_answers_come_in_order_whoever_is_first() {
        let all: Vec<u64> = (0..200).collect();
        let slow = |one: &u64| {
            (0..(200 - one) * 500).for_each(|step| _ = std::hint::black_box(step));
            *one
        };
        for at_once in [0, 1, 7, 300] {
            let mut told = Vec::new();
            each(&all, at_once, slow, |one, answer| told.push((*one, answer)));
            assert_eq!(told, all.iter().map(|one| (*one, *one)).collect::<Vec<_>>());
        }
        assert_eq!(answers(&[] as &[u8], 3, |one| *one), Vec::<u8>::new());
    }
}
