# Mod package (PKG)
What the mod ships and how its script hooks into the game: modDesc.xml, the texts the player reads, the shipped
files and what loading the script does.

## modDesc
- **PKG-001** modDesc.xml has the English title "Recoup Money", the author "DTM Mods, Fennell", the icon
  `icon_recoupMoney.dds`, supports multiplayer and loads one script, `scripts/RecoupMoney.lua`.
- **PKG-002** The English texts are `Contents of %s sold for %s: %s` (`recoupMoney_notification`) and `%d more`
  (`recoupMoney_more`), and the script uses exactly these two keys.
- **PKG-003** The mod has no hotkeys: modDesc declares no actions or input bindings, and the English description
  says `Hotkeys: none` and names the console command as `rmList [farmId]`, the name and parameter hint the script
  registers (CMD-001).
- **PKG-004** Every file modDesc names ships with the mod: the script and the icon.

## Loading
- **PKG-010** Loading the script puts the payout in front of the game's `Placeable.onSell` (see PAY-001) and
  registers the mod's event listener, which adds the console command when a savegame loads.
