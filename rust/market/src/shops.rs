//! Which shop a record is of: that of a seller, or, where the seller's name did not read, the one with a title.

/// A shop in one world. A seller and a title are never the same shop, also where one seller is called what another's title says. `S`: `String`, or `&str` where
/// it is only looked at.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum ShopId<S = String> {
    Seller(S),
    /// All shops with this title whose seller did not read are taken for one.
    Title(S),
}

impl ShopId<&str> {
    pub fn owned(self) -> ShopId {
        match self {
            Self::Seller(name) => ShopId::Seller(name.to_owned()),
            Self::Title(title) => ShopId::Title(title.to_owned()),
        }
    }
}

impl ShopId {
    pub fn borrowed(&self) -> ShopId<&str> {
        match self {
            Self::Seller(name) => ShopId::Seller(name),
            Self::Title(title) => ShopId::Title(title),
        }
    }
}

/// The open shop, whose own prices must not make the values that its rows are judged against. In another player's shop these are its seller and its title, since
/// it can have been looked at before with its seller's name covered. In the player's own it is the seller alone: others' shops can have its title.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash)]
pub struct LeftOut(Vec<ShopId>);

impl LeftOut {
    /// `title`: None in the player's own shop. An empty text says as little as none.
    pub fn of(seller: Option<&str>, title: Option<&str>) -> Self {
        let told = |text: Option<&str>| text.filter(|text| !text.is_empty()).map(str::to_owned);
        Self(told(seller).map(ShopId::Seller).into_iter().chain(told(title).map(ShopId::Title)).collect())
    }

    pub fn has(&self, shop: ShopId<&str>) -> bool {
        self.0.iter().any(|one| one.borrowed() == shop)
    }
}
