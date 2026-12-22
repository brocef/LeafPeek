"use client";
// The place of an item's icon beside a name. Every row of a column with items has it, so that nothing moves when an icon
// arrives. The name says what the item is, so the picture has an empty description.
import { useItemIcons } from "./icons.js";

export function ItemIcon({ item }: { item: number | undefined }) {
  const { versions } = useItemIcons();
  const version = item !== undefined && versions !== null && Object.hasOwn(versions, item) ? versions[item] : null;
  return (
    <span className="lp-item-icon">
      {version !== null && <img key={item} src={`/item-icons/${item}-${version}.png`} alt="" />}
    </span>
  );
}
