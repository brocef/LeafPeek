//! What an NPC shop pays the player for one item, in words: beside a row of the own shop, for the item under the mouse, and on the page. The prices are OSMS's
//! (docs/game-data.md). It is not a market value, and nothing is said where it is not known.

use reader::tables::items;

use crate::prices::{self, UNKNOWN, Values};
use crate::stacks::whole_stack;
use crate::under_mouse::LETTERS;

/// What an NPC shop pays for one item.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct NpcPrice {
    pub mesos: u32,
    /// Of throwing stars it is the price of the stack, and each star in it adds a little.
    pub stack: bool,
}

impl NpcPrice {
    /// Of the item with this full name; None where it is not known, or where items of the name differ in it.
    pub fn of(name: &str) -> Option<Self> {
        let mesos = items::npc_price(name)?;
        let stack = items::all_named(name).flat_map(|item| item.ids).any(|id| whole_stack(Some(i64::from(*id))));
        Some(Self { mesos, stack })
    }

    /// "300", or "1,500+" for throwing stars. In full on the page too, where other prices are written with three figures: it is a bound to compare with.
    pub fn figure(self) -> String {
        format!("{}{}", prices::money(f64::from(self.mesos)), if self.stack { "+" } else { "" })
    }

    /// "NPC 300". `each`: beside a row that sells several in a bundle, "NPC 3 each".
    pub fn beside(self, each: bool) -> String {
        format!("NPC {}{}", self.figure(), if each { " each" } else { "" })
    }
}

/// What is said of the item under the mouse: "NPC 12, market sold 300, listed 350", without what is not known; None where nothing is. It has at most the letters
/// that the overlay's panel does not cut: only a damaged record can make it longer, and then the listed value is left out first, then the sold one.
pub fn under_mouse(price: Option<NpcPrice>, values: &Values) -> Option<String> {
    let npc = price.map(|price| price.beside(false));
    let sold = values.sold.as_ref().map(|value| prices::brief(value.price));
    let listed = values.listed.as_ref().map(|value| prices::brief(value.price));
    let with = |market: String| npc.iter().cloned().chain([market]).collect::<Vec<_>>().join(", ");
    let or_none = |value: &Option<String>| value.clone().unwrap_or_else(|| UNKNOWN.to_owned());
    let both = (sold.is_some() || listed.is_some()).then(|| with(format!("market sold {}, listed {}", or_none(&sold), or_none(&listed))));
    let buyers = sold.as_ref().map(|sold| with(format!("market sold {sold}")));
    [both, buyers, npc.clone()].into_iter().flatten().find(|line| line.chars().count() <= LETTERS)
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;
    use crate::prices::{MarketValue, What};

    fn values(sold: Option<f64>, listed: Option<f64>) -> Values {
        let value = |what, price: Option<f64>| price.map(|price| MarketValue { price, how: String::new(), what, seen: None });
        Values { sold: value(What::Sold, sold), listed: value(What::Listed, listed) }
    }

    fn paid(mesos: u32) -> Option<NpcPrice> {
        Some(NpcPrice { mesos, stack: false })
    }

    #[test]
    fn beside_a_row_it_says_each_for_a_bundle_and_a_plus_for_throwing_stars() {
        let said = |name, each| NpcPrice::of(name).map(|price| price.beside(each));
        assert_eq!(said("Brown Skullcap", false).unwrap(), "NPC 300");
        assert_eq!(NpcPrice { mesos: 3, stack: false }.beside(true), "NPC 3 each");
        assert_eq!(said("Kumbi Throwing Stars", false).unwrap(), "NPC 1,500+");
        assert_eq!(said("Hwabi Throwing Stars", false).unwrap(), "NPC 25,000+");
        assert!(said("Red Potion", false).unwrap().starts_with("NPC "));
        for name in ["Arrows for Bows", "Leaf", "Blue Moon", "No Such Item"] {
            assert_eq!(said(name, false), None);
        }
    }

    #[test]
    fn under_the_mouse_only_what_is_known_is_said() {
        assert_eq!(under_mouse(paid(12), &values(Some(300.0), Some(350.0))).unwrap(), "NPC 12, market sold 300, listed 350");
        assert_eq!(under_mouse(paid(12), &values(None, None)).unwrap(), "NPC 12");
        assert_eq!(under_mouse(None, &values(Some(300.0), None)).unwrap(), "market sold 300, listed -");
        assert_eq!(under_mouse(paid(12), &values(None, Some(350.0))).unwrap(), "NPC 12, market sold -, listed 350");
        assert_eq!(under_mouse(None, &values(None, None)), None);
    }

    #[test]
    fn the_line_has_47_letters_at_most_and_the_npc_price_stays() {
        let dearest = Some(NpcPrice { mesos: 999_999, stack: true });
        let longest = under_mouse(dearest, &values(Some(99_999.0), Some(99_999.0))).unwrap();
        assert_eq!((longest.as_str(), longest.chars().count()), ("NPC 999,999+, market sold 99,999, listed 99,999", LETTERS));
        // Only a damaged record holds such prices
        assert_eq!(under_mouse(dearest, &values(Some(99_999.0), Some(1e30))).unwrap(), "NPC 999,999+, market sold 99,999");
        assert_eq!(under_mouse(dearest, &values(Some(1e40), Some(350.0))).unwrap(), "NPC 999,999+");
        assert_eq!(under_mouse(None, &values(Some(1e40), Some(350.0))), None);
    }
}
