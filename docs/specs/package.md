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

## Docs
- **PKG-005** The docs follow modDesc's `<version>`: PATCH_NOTES.md and the README's patch notes each have a
  `## <version>` / `### <version>` heading for it, the README's patch notes start with it (newest first), and the
  ModHub upload sheet (modhub/README.md) shows it as its Version, one digit group per box.
- **PKG-006** The ModHub upload sheet names the languages the mod itself has, as modDesc has them: the title, the
  description and the in-game texts, each with its language codes.

## Loading
- **PKG-010** Loading the script puts the payout in front of the game's `Placeable.onSell` (see PAY-001) and
  registers the mod's event listener, which adds the console command when a savegame loads.
