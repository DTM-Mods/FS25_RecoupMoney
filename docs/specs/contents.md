# Building contents (CONT)
What counts as the goods stored in a building when it is sold or listed with `rmList`. The mod reads the
building's specializations the way the game's silos, silo extensions, husbandries, production points, manure
heaps and bunker silos keep their goods, so mod buildings with the same layout are covered too.

## Storages
- **CONT-001** The goods of a building are read from each of its specializations, that is every field of the
  placeable whose name starts with `spec_` and whose value is a table: the specialization's `storage`, every entry
  of its `storages` list, the `storage` of its `productionPoint` and its `manureHeap`. Fields whose key is not
  text are skipped. Storages kept anywhere else on the placeable are not counted (the trough feed of CONT-020 and
  the bunker silo of CONT-030 are read on their own).
- **CONT-002** A storage's amounts are what its `getFillLevels()` returns when that is a table, otherwise its
  `fillLevels` table. A storage with neither, and a `storage` or list entry that is not a table, adds nothing.
- **CONT-003** A storage that several specializations point at (a husbandry's milk, straw and manure) is counted
  once.
- **CONT-004** The same fill type held in several storages of one building is added up into one amount.

## Amounts
- **CONT-010** An amount counts only when its fill type is a number other than `FillType.UNKNOWN` and its level is
  a number above 0.5 liters; 0.5 liters or less, levels that are not numbers and fill type keys that are not
  numbers are left out.

## Feed
- **CONT-020** Feed in an animal pen's trough (the `fillLevels` of `spec_husbandryFood`) counts when the food
  specialization has no `storage` of its own. When it has one, only that storage counts (once), not the
  `fillLevels` beside it.

## Bunker silo
- **CONT-030** A bunker silo (`spec_bunkerSilo.bunkerSilo`) counts its fill level as its input fill type (chaff)
  while it is being filled or fermenting, and as its output fill type (silage) once it is fermented or being
  emptied (`BunkerSilo.STATE_FERMENTED`, `BunkerSilo.STATE_DRAIN`).
- **CONT-031** A bunker silo without a state, or a game without the `BunkerSilo` class, counts as its input fill
  type; a bunker silo whose fill level is not a number adds nothing.

## In the game
- **CONT-040** Selling a real silo, silo extension, production point, animal pen with feed, manure heap or bunker
  silo in the game pays for what it holds, because the game keeps their goods in the fields CONT-001 to CONT-030
  read. [manual]
