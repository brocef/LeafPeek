//! How programs receive events. Every subscription has its own queue, so a program that is slow, stuck or failing affects only itself. Follows
//! `leafpeek/engine/subscriptions.py`.

use std::collections::{BTreeSet, VecDeque};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use types::{Data, Event};

use crate::log::Log;

/// Frequent events that can wait.
const MOST_FREQUENT: usize = 1_000;
/// Events of any kind that can wait.
const MOST: usize = 10_000;
/// Kinds of events that have another name since 2026-12-10. Asking for an old one gets a warning in the log.
const RENAMED: [(&str, &str); 2] = [("session_ended", "stint_ended"), ("session_started", "stint_started")];

/// What is behind a lock, also when a thread broke off while it held it: each change here is whole by itself.
pub(crate) fn locked<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

#[derive(Default)]
struct Waiting {
    frequent: VecDeque<Event>,
    others: VecDeque<Event>,
    /// How many were dropped, by kind, in the order in which each kind first was; and the last of them.
    dropped: Vec<(&'static str, i64)>,
    last_dropped: Option<Event>,
    closing: Option<Event>,
    ended: bool,
}

pub struct Subscription {
    kinds: BTreeSet<String>,
    waiting: Mutex<Waiting>,
    changed: Condvar,
    log: Log,
}

impl Subscription {
    /// For events of these kinds. "value_changed:hp" stands for the changes of one value.
    pub fn new<S: Into<String>>(kinds: impl IntoIterator<Item = S>, log: Log) -> Self {
        let log = log.of("engine.subscriptions");
        let kinds: BTreeSet<String> = kinds.into_iter().map(Into::into).collect();
        for (old, new) in RENAMED.iter().filter(|(old, _)| kinds.contains(*old)) {
            log.warning(&format!("a subscription asks for {old}, which is now called {new}"));
        }
        Self { kinds, waiting: Mutex::default(), changed: Condvar::new(), log }
    }

    fn wants(&self, event: &Event) -> bool {
        let one = |name: &str| self.kinds.contains(&format!("value_changed:{name}"));
        self.kinds.contains(event.kind) || event.kind == "value_changed" && event.get("new").and_then(Data::values).is_some_and(|new| new.names().any(one))
    }

    pub fn offer(&self, event: &Event) {
        let mut waiting = locked(&self.waiting);
        if waiting.ended || !self.wants(event) {
            return;
        }
        if event.frequent { &mut waiting.frequent } else { &mut waiting.others }.push_back(event.clone());
        if waiting.frequent.len() > MOST_FREQUENT
            && let Some(gone) = waiting.frequent.pop_front()
        {
            match waiting.dropped.iter_mut().find(|(kind, _)| *kind == gone.kind) {
                Some((_, count)) => *count += 1,
                None => waiting.dropped.push((gone.kind, 1)),
            }
            waiting.last_dropped = Some(gone);
        }
        if waiting.frequent.len() + waiting.others.len() > MOST {
            let reason = format!("more than {MOST} events were waiting");
            let kinds: Vec<&str> = self.kinds.iter().map(String::as_str).collect();
            self.log.warning(&format!("a subscription to {} was closed: {reason}", kinds.join(", ")));
            let closing = Event { kind: "subscription_closed", data: vec![("reason", reason.into())], frequent: false, ..event.clone() };
            *waiting = Waiting { closing: Some(closing), ended: true, ..Waiting::default() };
        }
        self.changed.notify_one();
    }

    /// The events that arrived since the last call, in order.
    pub fn poll(&self) -> Vec<Event> {
        let mut waiting = locked(&self.waiting);
        let mut events: Vec<Event> = std::mem::take(&mut waiting.frequent).into_iter().chain(std::mem::take(&mut waiting.others)).collect();
        events.sort_by_key(|event| event.sequence);
        let dropped = std::mem::take(&mut waiting.dropped);
        if let Some(last) = waiting.last_dropped.as_ref().filter(|_| !dropped.is_empty()) {
            let data = vec![("kinds", Data::Counts(dropped))];
            events.insert(0, Event { kind: "events_dropped", data, frequent: false, ..last.clone() });
        }
        events.extend(waiting.closing.take());
        events
    }

    /// No more events; those waiting can still be polled.
    pub fn end(&self) {
        locked(&self.waiting).ended = true;
        self.changed.notify_all();
    }

    /// Calls the function with each event until the subscription ends.
    fn deliver(&self, mut function: impl FnMut(&Event)) {
        loop {
            let nothing = |waiting: &mut Waiting| waiting.frequent.is_empty() && waiting.others.is_empty() && waiting.closing.is_none() && !waiting.ended;
            drop(self.changed.wait_while(locked(&self.waiting), nothing).unwrap_or_else(PoisonError::into_inner));
            let events = self.poll();
            if events.is_empty() {
                return;
            }
            for event in &events {
                if catch_unwind(AssertUnwindSafe(|| function(event))).is_err() {
                    self.log.error(&format!("a function subscribed to {} failed", event.kind)); // a program's mistake must not stop delivery
                }
            }
        }
    }
}

/// All subscriptions of one engine.
pub struct Subscriptions {
    all: Mutex<Vec<Arc<Subscription>>>,
    threads: Mutex<Vec<JoinHandle<()>>>,
    log: Log,
}

impl Subscriptions {
    pub fn new(log: Log) -> Self {
        Self { all: Mutex::default(), threads: Mutex::default(), log }
    }

    pub fn subscribe<S: Into<String>>(&self, kinds: impl IntoIterator<Item = S>) -> Arc<Subscription> {
        let found = Arc::new(Subscription::new(kinds, self.log.clone()));
        locked(&self.all).push(found.clone());
        found
    }

    /// Calls a function with each event of a kind, on a thread of its own. The error says why no thread could be started, as in a browser.
    pub fn on(&self, kind: &str, function: impl FnMut(&Event) + Send + 'static) -> std::io::Result<()> {
        let its = self.subscribe([kind]);
        let thread = thread::Builder::new().name(format!("leafpeek on {kind}")).spawn(move || its.deliver(function))?;
        locked(&self.threads).push(thread);
        Ok(())
    }

    pub fn publish(&self, events: &[Event]) {
        let all = locked(&self.all).clone();
        for event in events {
            all.iter().for_each(|one| one.offer(event));
        }
    }

    /// Ends every subscription, giving functions `patience` in all to handle what is waiting.
    pub fn close(&self, patience: Duration) {
        locked(&self.all).iter().for_each(|one| one.end());
        let threads = std::mem::take(&mut *locked(&self.threads));
        // One that closes the program from inside its own function is not waited for.
        ended_within(threads.into_iter().filter(|thread| thread.thread().id() != thread::current().id()).collect(), patience);
    }
}

/// Waits until these threads have ended, but no longer than `patience` in all. Whether they have. Rust's `join` has no limit of its own, so another
/// thread waits for them and says so.
pub(crate) fn ended_within(threads: Vec<JoinHandle<()>>, patience: Duration) -> bool {
    if threads.iter().all(JoinHandle::is_finished) {
        return true;
    }
    let (tell, told) = std::sync::mpsc::channel();
    let waiter = thread::Builder::new().name("leafpeek waits".to_owned()).spawn(move || {
        for thread in threads {
            drop(thread.join());
        }
        let _ = tell.send(());
    });
    waiter.is_ok() && told.recv_timeout(patience).is_ok()
}

/// Follows `tests/test_subscriptions.py`.
#[cfg(test)]
mod tests {
    use std::sync::mpsc::channel;
    use std::time::Instant;

    use types::{Value, Values};

    use super::*;

    const PATIENCE: Duration = Duration::from_secs(20);

    fn event(number: i64, kind: &'static str, frequent: bool) -> Event {
        let value = if number % 2 == 0 { "mp" } else { "hp" };
        let new = Values(vec![(value, Some(Value::Whole(number)))]);
        Event { kind, stint: 1, time: number as f64, sequence: number, data: vec![("new", new.into())], frequent }
    }

    fn numbers(events: &[Event]) -> Vec<i64> {
        events.iter().map(|event| event.sequence).collect()
    }

    /// Subscriptions, and what they say in the log.
    fn logged() -> (Subscriptions, Arc<Mutex<Vec<String>>>) {
        let lines: Arc<Mutex<Vec<String>>> = Arc::default();
        let said = lines.clone();
        (Subscriptions::new(Log::to(move |_, line| locked(&said).push(line.to_owned()))), lines)
    }

    #[test]
    fn each_gets_every_event_that_it_asked_for_in_order() {
        let (all, _) = logged();
        let (first, second, hp, other) =
            (all.subscribe(["value_changed"]), all.subscribe(["value_changed"]), all.subscribe(["value_changed:hp"]), all.subscribe(["stint_started"]));
        all.publish(&[event(1, "value_changed", true), event(2, "value_changed", true), event(3, "stint_started", false)]);
        assert_eq!([&first, &second, &hp, &other].map(|one| numbers(&one.poll())), [vec![1, 2], vec![1, 2], vec![1], vec![3]]);
        assert!(first.poll().is_empty());
    }

    #[test]
    fn an_old_name_gets_a_warning() {
        let (all, lines) = logged();
        all.subscribe(["session_ended", "level_up"]);
        assert_eq!(*locked(&lines), ["a subscription asks for session_ended, which is now called stint_ended"]);
    }

    #[test]
    fn of_too_many_frequent_events_the_oldest_go_and_that_is_said() {
        let (all, _) = logged();
        let one = all.subscribe(["value_changed", "level_up"]);
        all.publish(&[event(1, "level_up", false)]);
        all.publish(&(2..1004).map(|number| event(number, "value_changed", true)).collect::<Vec<_>>());
        let events = one.poll();
        assert_eq!(events.first().and_then(|event| event.get("kinds")), Some(&Data::Counts(vec![("value_changed", 2)])));
        assert_eq!(events.first().map(|event| (event.kind, event.sequence, event.frequent)), Some(("events_dropped", 3, false)));
        assert_eq!(numbers(&events).into_iter().skip(1).collect::<Vec<_>>(), std::iter::once(1).chain(4..1004).collect::<Vec<_>>());
        assert!(one.poll().is_empty());
    }

    #[test]
    fn one_that_nobody_fetches_is_closed_and_told_why() {
        let (all, lines) = logged();
        let (stuck, fine) = (all.subscribe(["level_up"]), all.subscribe(["level_up"]));
        for number in 0..10_001 {
            all.publish(&[event(number, "level_up", false)]);
            if number == 9_999 {
                fine.poll();
            }
        }
        let closed = stuck.poll();
        assert_eq!(closed.iter().map(|event| event.kind).collect::<Vec<_>>(), ["subscription_closed"]);
        assert_eq!(closed.first().and_then(|event| event.get("reason")).and_then(Data::text), Some("more than 10000 events were waiting"));
        all.publish(&[event(20_000, "level_up", false)]);
        assert!(stuck.poll().is_empty());
        assert_eq!(numbers(&fine.poll()), [10_000, 20_000]);
        assert_eq!(*locked(&lines), ["a subscription to level_up was closed: more than 10000 events were waiting"]);
    }

    #[test]
    fn a_function_that_never_returns_or_breaks_off_affects_only_itself() -> Result<(), std::io::Error> {
        let (all, lines) = logged();
        let ((release, held), (tell, told)) = (channel::<()>(), channel());
        all.on("value_changed", move |_| _ = held.recv_timeout(PATIENCE))?;
        all.on("value_changed", |event| assert!(event.sequence < 0, "a mistake in a program"))?;
        all.on("value_changed", move |event| _ = tell.send(event.sequence))?;
        all.publish(&[event(1, "value_changed", true), event(2, "value_changed", true)]);
        assert_eq!([told.recv_timeout(PATIENCE), told.recv_timeout(PATIENCE)], [Ok(1), Ok(2)]);
        let started = Instant::now();
        all.close(Duration::from_millis(500));
        assert!(started.elapsed() < PATIENCE / 2);
        assert_eq!(*locked(&lines), ["a function subscribed to value_changed failed"; 2]);
        drop(release);
        Ok(())
    }

    #[test]
    fn closing_first_delivers_what_is_waiting() -> Result<(), std::io::Error> {
        let (all, _) = logged();
        let ((go, held), (tell, told)) = (channel::<()>(), channel());
        all.on("value_changed", move |event| {
            if event.sequence == 0 {
                let _ = held.recv_timeout(PATIENCE);
            }
            let _ = tell.send(event.sequence);
        })?;
        all.publish(&(0..10).map(|number| event(number, "value_changed", true)).collect::<Vec<_>>());
        locked(&all.all).iter().for_each(|one| one.end()); // the first thing that `close` does
        drop(go);
        all.close(PATIENCE);
        assert_eq!(told.try_iter().collect::<Vec<_>>(), (0..10).collect::<Vec<_>>());
        Ok(())
    }
}
