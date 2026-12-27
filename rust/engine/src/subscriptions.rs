//! How programs receive events. Every subscription has its own queue, so a program that is slow, stuck or failing affects only itself. Follows
//! `leafpeek/engine/subscriptions.py`.

use std::collections::{BTreeSet, VecDeque};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use crate::event::{Data, Datum, Event};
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
        let kinds: BTreeSet<String> = kinds.into_iter().map(Into::into).collect();
        for (old, new) in RENAMED.iter().filter(|(old, _)| kinds.contains(*old)) {
            log.warning(&format!("a subscription asks for {old}, which is now called {new}"));
        }
        Self { kinds, waiting: Mutex::default(), changed: Condvar::new(), log }
    }

    fn wants(&self, event: &Event) -> bool {
        let one = |name: &str| self.kinds.contains(&format!("value_changed:{name}"));
        self.kinds.contains(event.kind) || event.kind == "value_changed" && event.data.values("new").is_some_and(|new| new.iter().any(|(name, _)| one(name)))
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
            let closing = Event { kind: "subscription_closed", data: [("reason", reason.into())].into(), frequent: false, ..event.clone() };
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
            let data = Data::from([("kinds", Datum::Counts(dropped))]);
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
