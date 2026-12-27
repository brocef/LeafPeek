//! Finds the panels of the game in a picture and reads them.

pub mod analysis;
mod constants;
mod exp_need;
pub mod kept;
pub mod names;
pub mod panels;
pub mod player_shop;
pub mod pointer;
mod scale;
pub mod shop;
pub mod shop_bar;
pub mod shop_rows;
pub mod slots;
mod status_bar;
pub mod tables;

/// Steps from inside the readers, for the comparison with Python only.
pub mod proof {
    pub use crate::constants::{Part, constant};
    pub use crate::scale::{exactly_doubled, spread};
    pub use crate::status_bar::{default_scales, drawn_badge};
}

pub use analysis::{Asked, analyse, analyse_in_steps};
pub use exp_need::{Relation, Told, may_be_same, need, relation};
pub use kept::Kept;
