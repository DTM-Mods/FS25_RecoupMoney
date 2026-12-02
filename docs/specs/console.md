# Console command (CMD)
The console command `rmList` shows, for one farm, every building holding goods and what selling it would pay,
without selling anything.

## rmList
- **CMD-001** `rmList` is added to the console when a savegame loads, with the description `Recoup Money: what
  selling each placeable's contents would pay` and the parameter hint `[farmId]`, and removed when leaving it.
- **CMD-002** `rmList <farmId>` lists that farm's buildings; without an argument, or with one that is not a number,
  it lists the buildings of the player's own farm.
- **CMD-003** It prints `RecoupMoney - farm <id>`, then for each building of that farm holding goods (at least one
  fill type counted by CONT-010) `<name>: <money>` and one line per fill type as in PAY-021, with the values a sale
  would pay now (PRICE-030). A building whose name is nil shows as `?`. Buildings of other farms and empty
  buildings are left out.
- **CMD-004** It answers `<n> placeable(s) holding goods worth <money> in total`, the sum of the listed totals.
  Buildings whose goods are worth less than 1 are listed and counted too.
- **CMD-005** Without a placeable system it answers `No placeables`.
- **CMD-006** Listing pays nothing and doesn't mark any building as paid: selling a listed building later still
  pays (PAY-005).
