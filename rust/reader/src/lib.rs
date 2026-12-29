//! Finds the panels of the game in a picture and reads them.

pub mod analysis;
pub mod before_play;
pub mod cash_shop;
pub mod change_channel;
pub mod character_info;
mod constants;
pub mod descriptions;
pub mod display_mode;
pub mod dragged_item;
pub mod exp_need;
pub mod gain_messages;
pub mod inventory;
pub mod kept;
pub mod level_and_exp;
mod line_ink;
pub mod minimap;
pub mod name_box;
pub mod names;
pub mod panels;
pub mod plain_view;
pub mod player_shop;
pub mod pointer;
pub mod scale;
pub mod shop;
pub mod shop_bar;
pub mod shop_rows;
pub mod showable;
pub mod slots;
pub mod status_bar;
pub mod tables;
pub mod to_sell;
pub mod world_channel;

/// Steps from inside the readers, for the comparison with Python only.
pub mod proof {
    pub use crate::before_play::book_scores;
    pub use crate::cash_shop::shop_scores;
    pub use crate::constants::{Part, constant};
    pub use crate::scale::{exactly_doubled, spread};
    pub use crate::status_bar::{default_scales, drawn_badge};
    pub use crate::tables::sha256::first_eight;
    pub use crate::world_channel::red;
}

pub use analysis::{Asked, analyse, analyse_in_steps};
pub use exp_need::{Relation, Told, may_be_same, need, relation};
pub use kept::Kept;
