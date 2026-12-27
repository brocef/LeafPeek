//! Finds the panels of the game in a picture and reads them.

pub mod analysis;
mod exp_need;
pub mod kept;
mod names;
pub mod panels;
mod pointer;
mod scale;
mod shop;
mod shop_rows;
mod slots;
mod status_bar;
pub mod tables;

pub use analysis::{Asked, analyse, analyse_in_steps};
pub use exp_need::{Relation, Told, may_be_same, need, relation};
pub use kept::Kept;
