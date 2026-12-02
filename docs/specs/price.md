# Prices (PRICE)
What each fill type in a building is paid at, and what the whole building's contents are worth. Every fill type
is paid at the best price a selling point currently offers, the same prices the game's price list shows; goods
that no selling point buys are paid at their base price.

## Selling points
- **PRICE-001** Prices come from the unloading stations of the game's storage system that are selling points
  (`isSellingPoint`), are shown in the price list (`hideFromPricesMenu` not set), have accepted fill types and a
  `getEffectiveFillTypePrice` function. Other unloading stations are not asked.
- **PRICE-002** A selling point that belongs to the building being valued (its `owningPlaceable`) is left out.
- **PRICE-003** Without a storage system, or one without `getUnloadingStations`, no selling point is used and every
  fill type is paid at its base price (PRICE-020).

## Best price
- **PRICE-010** Each fill type is paid at the highest effective price per liter among the selling points that
  accept it, which is the price the price list shows.
- **PRICE-011** A selling point that does not accept the fill type is not asked; a price that is not a number, or
  is 0 or below, does not count.

## Base price
- **PRICE-020** A fill type that no selling point buys at a price above 0 (chaff, manure, ...) is paid at its base
  price: what the economy manager's `getPricePerLiter` returns, or the fill type's own `pricePerLiter` when the
  economy manager has no such function or it returns no number, or 0 when the fill type has no price.
- **PRICE-021** A negative base price pays 0. A fill type the fill type manager doesn't know has a base price of 0,
  whatever the economy manager says; a selling point that buys it still pays its price (PRICE-010).
- **PRICE-022** `PAY_UNSOLD_AT_BASE_PRICE` is true as shipped; set to false, goods that no selling point buys pay
  nothing.

## Value
- **PRICE-030** A fill type's value is its amount in liters times its price per liter times the payout share
  `PAYOUT_FACTOR`, which is 1.0 (100 %) as shipped. The building's total is the sum of the values, rounded down to
  a whole amount of money.
- **PRICE-031** The lines of a building are sorted by value, highest first, and equal values by title, A to Z. A
  line's title is the fill type's title, or its name when it has no title, or the fill type index as text when
  the fill type manager doesn't know it.
