// Which shop a record is of: that of a seller, or, where the seller's name did not read, the one with a title. After rust/market/src/shops.rs.

/** A shop in one world, as a text, so that two are the same when their texts are. A seller and a title are never the same shop, also where one seller is called what another's title says. */
export type ShopId = `seller ${string}` | `title ${string}`;

export const sellersShop = (seller: string): ShopId => `seller ${seller}`;
/** All shops with this title whose seller did not read are taken for one. */
export const titledShop = (title: string): ShopId => `title ${title}`;

/**
 * The open shop, whose own prices must not make the values that its rows are judged against. In another player's shop these are its seller and its title, since it can have been looked at before with its seller's name covered.
 * In the player's own it is the seller alone: others' shops can have its title.
 */
export type LeftOut = readonly ShopId[];

/** @param title null in the player's own shop. An empty text says as little as none */
export const leftOut = (seller: string | null, title: string | null): LeftOut => [...(seller ? [sellersShop(seller)] : []), ...(title ? [titledShop(title)] : [])];
