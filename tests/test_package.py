"""Mod package (docs/specs/package.md, PKG): modDesc.xml, texts, shipped files and loading the script."""
import re

from harness import ROOT, SCRIPT, check, english_texts, moddesc, new_game, test


@test
def moddesc_basics():
    md = moddesc()
    check(md.findtext("title/en") == "Recoup Money", "PKG-001 the English title is Recoup Money")
    check(md.findtext("author") == "DTM Mods, Fennell", "PKG-001 the author is DTM Mods, Fennell")
    check(md.findtext("iconFilename") == "icon_recoupMoney.dds", "PKG-001 the icon is icon_recoupMoney.dds")
    check(md.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")
    files = [f.get("filename") for f in md.find("extraSourceFiles")]
    check(files == [SCRIPT], f"PKG-001 one script, scripts/RecoupMoney.lua: {files}")


@test
def english_texts_and_keys():
    texts = english_texts()
    check(texts == {"recoupMoney_notification": "Contents of %s sold for %s: %s", "recoupMoney_more": "%d more"},
          f"PKG-002 the two English texts: {texts}")
    used = set(re.findall(r'getText\("(\w+)"\)', (ROOT / SCRIPT).read_text(encoding="utf-8")))
    check(used == set(texts), f"PKG-002 the script uses exactly these keys: {used}")


@test
def no_hotkeys_and_the_console_command_in_the_description():
    md = moddesc()
    check(md.find("actions") is None and md.find("inputBinding") is None, "PKG-003 no actions or input bindings")
    en = md.findtext("description/en")
    check("Hotkeys: none" in en, "PKG-003 the English description says Hotkeys: none")
    game = new_game()
    c = game.ev("consoleCommands.rmList")
    check(f"Console command: rmList {c.parameters} " in en,
          "PKG-003 the description names the console command as the script registers it: rmList [farmId]")


@test
def every_named_file_ships():
    md = moddesc()
    for rel in [f.get("filename") for f in md.find("extraSourceFiles")] + [md.findtext("iconFilename")]:
        check((ROOT / rel).is_file(), f"PKG-004 {rel} ships with the mod")


@test
def loading_hooks_on_sell_and_registers_the_listener():
    # the game's own onSell, wrapped before the mod loads so the order of the calls is recorded
    setup = """
        order = {}
        local base = Placeable.onSell
        gameOnSell = function(self) order[#order + 1] = "game" return base(self) end
        Placeable.onSell = gameOnSell
    """
    game = new_game(load_map=False, setup=setup)
    check(game.ev("Placeable.onSell ~= gameOnSell"), "PKG-010 Placeable.onSell is hooked")
    check(game.ev("#listeners == 1 and listeners[1] == RecoupMoney"), "PKG-010 the mod's event listener is registered")
    game.run("""
        newStation({[FT.WHEAT] = 0.5})
        P = newPlaceable(1)
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000})}
        local pay = RecoupMoney.payOut
        RecoupMoney.payOut = function(p) order[#order + 1] = "payout" return pay(p) end
        Placeable.onSell(P)
    """)
    order = list(game.ev("order").values())
    check(order == ["payout", "game"] and game.ev("lastMoney().amount") == 500,
          f"PKG-010 the payout runs first, then the game's own onSell: {order}")


def _version_headings(text, level):
    return re.findall(r"^" + "#" * level + r" (\d+(?:\.\d+){3})\s*$", text, re.M)


@test
def docs_follow_the_moddesc_version():
    version = moddesc().findtext("version").strip()
    notes = (ROOT / "PATCH_NOTES.md").read_text(encoding="utf-8")
    check(version in _version_headings(notes, 2), f"PKG-005 PATCH_NOTES.md has a heading for {version}")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    headings = _version_headings(readme, 3)
    check(headings[:1] == [version], f"PKG-005 the README's patch notes start with {version}: {headings[:3]}")
    sheet = (ROOT / "modhub" / "README.md").read_text(encoding="utf-8")
    m = re.search(r"^\| Version \| ((?:`\d+` ?)+)\|", sheet, re.M)
    boxes = re.findall(r"`(\d+)`", m.group(1)) if m else []
    check(boxes == version.split("."), f"PKG-005 the ModHub sheet's Version is {version}: {boxes}")


@test
def modhub_sheet_names_the_mods_languages():
    md = moddesc()
    have = {
        "title": sorted(e.tag for e in md.find("title")),
        "description": sorted(e.tag for e in md.find("description")),
        "in-game texts": sorted({e.tag for t in md.find("l10n") for e in t}),
    }
    sheet = (ROOT / "modhub" / "README.md").read_text(encoding="utf-8")
    m = re.search(r"Languages in the mod itself \(modDesc\.xml\): (.+?)\. ", sheet)
    check(m is not None, "PKG-006 the ModHub sheet names the languages the mod itself has")
    said = {}
    for part in m.group(1).split(";"):
        name, _, codes = part.strip().partition(" `")
        said[name] = sorted(re.findall(r"(\w+)`", "`" + codes if codes else ""))
    check(said == have, f"PKG-006 the languages the sheet names match modDesc: {said} vs {have}")
