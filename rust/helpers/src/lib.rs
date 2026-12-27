//! Analyses that many programs need, built on the events and values (design section 8). Follows `leafpeek/helpers/`.
//!
//! Two kinds stand here. Those of `BUILT_IN` run in the engine after each observation and make events. The others are for plugins, each of which has its
//! own: it gives them its states and events and asks them.

pub mod covered;
mod deaths;
mod exp;
mod gains;
mod numbers;
pub mod presence;
pub mod rates;
pub mod remembered;
pub mod shop_slots;
pub mod shop_window;
mod stretches;
pub mod whereabouts;

use engine::HelperKind;

pub use deaths::Deaths;
pub use exp::{ExpProgress, LevelUps};
pub use gains::Gains;
pub use presence::{Presence, Silence};
pub use rates::{OwnRate, RateTracker};
pub use remembered::{RememberedRow, RememberedShop};
pub use shop_slots::{Page, ShopSlots, Spot};
pub use stretches::Stretches;

/// The helpers that come with LeafPeek, in the order in which they run.
pub const BUILT_IN: &[HelperKind] = &[
    HelperKind { name: "level_ups", requires: &[], produces: &[("level_up", false)], make: || Box::new(LevelUps) },
    HelperKind { name: "exp_progress", requires: &[], produces: &[("exp_progress", true)], make: || Box::new(ExpProgress::default()) },
    HelperKind { name: "deaths", requires: &["exp_progress"], produces: &[("died", false), ("death_updated", false), ("revived", false)], make: || Box::new(Deaths::default()) },
    HelperKind {
        name: "gains",
        requires: &[],
        produces: &[("exp_received", true), ("mesos_gained", true), ("item_gained", true), ("item_not_in_table", false)],
        make: || Box::new(Gains::default()),
    },
];
