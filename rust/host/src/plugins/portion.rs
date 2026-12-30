//! What a plugin gets of a state: the values, and the parts that did not read, of the panels that `reads` in its plugin.yaml names, beside those that every
//! plugin gets. So no plugin learns what is read for another one alone, such as the names of other players in a shop. The places of the panels are for every
//! plugin (docs/plugins.md, "What your plugin reads").

use std::collections::BTreeSet;

use reader::analysis::ALL;
use types::Object;
use types::protocol::send::{self, Rule};

use super::Manifest;
use crate::core::ALWAYS_READ;

/// The values that no reader gives. The engine keeps them from the window "Change Channel" and the screens before the game, and every plugin gets them.
pub const OF_THE_ENGINE: [&str; 2] = ["server", "channel"];

/// None: everything, for a plugin that does not say what it reads, or not so that LeafPeek understands it. One that names every panel still gets no more than
/// those. Two that give the same are equal, whatever the plugins named.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Portion(Option<Given>);

#[derive(Debug, Clone, PartialEq, Eq)]
struct Given {
    values: BTreeSet<&'static str>,
    readers: BTreeSet<&'static str>,
}

impl Portion {
    pub fn of(manifest: &Manifest) -> Self {
        manifest.names.as_ref().map_or(Self(None), Self::of_panels)
    }

    /// A value or a reader that is in no list here is given to nobody, so a new one that somebody forgot is missed and not passed on by mistake.
    fn of_panels(named: &BTreeSet<String>) -> Self {
        let gets = |panel: &str| ALWAYS_READ.contains(&panel) || named.contains(panel);
        let of = |given: bool| ALL.iter().filter(move |panel| gets(panel.name()) == given).flat_map(|panel| panel.readers());
        let mut values: BTreeSet<_> = of(true).flat_map(|reader| reader.produces()).copied().chain(OF_THE_ENGINE).collect();
        let mut readers: BTreeSet<_> = of(true).map(|reader| reader.name()).collect();
        // What a panel that was not named gives too stays out
        for reader in of(false) {
            readers.remove(reader.name());
            reader.produces().iter().for_each(|value| _ = values.remove(value));
        }
        Self(Some(Given { values, readers }))
    }

    /// The same for a state that is JSON already.
    pub fn cut(&self, state: &mut Object) {
        if self.0.is_some() {
            send::cut(state, self);
        }
    }
}

impl Rule for Portion {
    fn value(&self, name: &str) -> bool {
        self.0.as_ref().is_none_or(|given| given.values.contains(name))
    }

    fn reader(&self, name: &str) -> bool {
        self.0.as_ref().is_none_or(|given| given.readers.contains(name))
    }
}
