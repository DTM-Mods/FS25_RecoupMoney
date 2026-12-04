# Payout on sale (PAY)
What happens when a building with goods in it is sold: the owner farm is paid what the contents are worth
(see PRICE-030), the server log lists what was sold, and the owner farm's players get a notification.

## When it pays
- **PAY-001** Selling a building pays for its contents just before the game's own `Placeable.onSell` runs, while
  its storages are still full; the game's own `onSell` still runs afterwards.
- **PAY-002** Only the server (or the host of a game) pays; on a client, and without a mission, nothing happens.
- **PAY-003** Nothing is paid for a building without an owner farm: no `getOwnerFarmId` function, a farm id of nil,
  the spectator farm (`FarmManager.SPECTATOR_FARM_ID`) or `FarmlandManager.NO_OWNER_FARM_ID`.
- **PAY-004** When the contents are worth less than 1 in total, nothing is paid, logged or shown.
- **PAY-005** A building is paid at most once: when the same placeable's `onSell` runs again after a payout, it pays
  nothing more. A building that was worth less than 1 is not marked, so it pays if it is sold again later with
  goods in it.
- **PAY-006** Called with no placeable, or with something that is not a table, the payout does nothing and raises
  no error.

## Money
- **PAY-010** The payout goes to the owner farm through the mission's `addMoney`, as the money type
  `MoneyType.HARVEST_INCOME` (`MoneyType.OTHER` when the game has no such type), added to the farm's finances and
  shown as a money change.

## Server log
- **PAY-020** The log gets `RecoupMoney: sold contents of '<name>' (farm <id>) for <money>`, with `?` as the name of
  a building without a `getName`, or whose name is nil, then one line per fill type, indented by two spaces, in the
  order of PRICE-031.
- **PAY-021** A line is the title left-aligned in 24 characters, a space, the amount in liters right-aligned in 12
  characters, ` l  x `, the price per 1000 liters, `/1000 l`, ` (base price)` when no selling point buys the fill
  type, ` = ` and the value. Money is formatted as in PAY-023.
- **PAY-022** Amounts in liters are rounded to whole liters and get a comma every three digits; a minus sign stays
  in front. A number Lua prints in exponent form (from 1e14 up) is shown the way Lua prints it.
- **PAY-023** Every amount of money the mod shows (the log, the notification and `rmList`) is formatted by the
  game's `formatMoney` without decimals and with the currency symbol in front (`formatMoney(value, 0, true, true)`).

## Notification
- **PAY-030** When the farm of the machine that pays is the owner farm (the host selling a building of their own
  farm), an in-game notification of the OK type says `Contents of <name> sold for <money>: <items>`.
- **PAY-031** The items are the first three lines, highest value first, each `<title> <amount> l` with the amount
  as in PAY-022, separated by `, `; when there are more than three, `<n> more` (the number of the others) ends the
  list.
- **PAY-032** No notification on the machine that pays when its own farm is not the owner farm (a dedicated server)
  or the mission has no `addIngameNotification`; the money is paid all the same.
- **PAY-033** In multiplayer, the players of the owner farm on their own games also get the notification (built in
  1.0.0.3): after every payout the server broadcasts it to all players' games as an event
  (`RecoupMoneyNotificationEvent`, not run on the server itself). A game whose player's farm is the owner farm shows
  it as in PAY-030 and PAY-031, with its own texts and fill type titles; the players of other farms see nothing.
- **PAY-034** The event carries the owner farm (UInt8), the building's name (string), the total (Int32), the number
  of items (UInt8), then per item the fill type index (UInt16) and the liters rounded to whole liters (Int32), and
  last the number of the other fill types (Int32), in this order. Money and liters beyond the Int32 range are sent
  as its largest value.
- **PAY-035** A notification event that reaches the server from a player's game shows nothing.
