//! What is known of an item's price by its name alone: what players paid and ask for it, what the player asked last, and what an NPC shop pays. All that tells of
//! an item outside a row's price group asks here, so that each place says the same.

use reader::tables::equipment::{self, Shared as SharedName};

use super::Analyzer;
use crate::checks::needs_hover;
use crate::db::Answer;
use crate::npc::NpcPrice;
use crate::prices::{OwnLast, Values};
use crate::store::Store;

/// Whether a name is that of items that differ, so that a price can be another item's.
pub(super) fn differs(name: &str) -> bool {
    equipment::shared(name) == Some(SharedName::Different)
}

/// Whether the records' prices of this name are of one thing. Those of equipment that takes scrolls depend on the piece (`groups`).
fn is_one(name: &str) -> bool {
    !needs_hover(name) && !differs(name)
}

impl Analyzer {
    /// The item's two market values without this seller's own prices, looking back `days`.
    pub(super) fn market(&self, store: &Store, name: &str, seller: Option<&str>, days: i64) -> Answer<Values> {
        if is_one(name) { self.values(store, name, seller, days) } else { Ok(Values::default()) }
    }

    /// The last price that the player listed the item for.
    pub(super) fn own(&self, store: &Store, name: &str) -> Answer<Option<OwnLast>> {
        if is_one(name) { Ok(self.own_last(store, name)?.filter(|last| last.prices.is_some())) } else { Ok(None) }
    }

    /// What an NPC shop pays for one. It is the same for every piece of equipment of a name, whatever its stats and scrolls.
    pub(super) fn npc(&self, name: &str) -> Option<NpcPrice> {
        NpcPrice::of(name).filter(|_| self.npc_prices)
    }
}
