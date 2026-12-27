//! Finds the panels of the game in a picture and reads them.

pub mod analysis;
mod exp_need;
pub mod kept;
pub mod panels;
mod scale;
mod status_bar;
pub mod tables;

pub use analysis::{Asked, analyse, analyse_in_steps};
pub use exp_need::{Relation, Told, may_be_same, need, relation};
pub use kept::Kept;
