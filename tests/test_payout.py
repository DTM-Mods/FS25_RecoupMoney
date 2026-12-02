"""Payout on sale (docs/specs/payout.md, PAY): when selling pays, the money, the log and the notification."""
from harness import check, english_texts, new_game, test

SILO = """
    newStation({[FT.WHEAT] = 0.5})
    P = newPlaceable(1, "Big silo")
    P.spec_silo = {storages = {newStorage({[FT.WHEAT] = 1000})}}
"""


def silo_game(setup=None):
    game = new_game(setup=setup)
    game.run(SILO)
    return game


@test
def selling_pays_before_the_game_empties_the_building():
    game = silo_game()
    game.sell("P")
    check(game.ev("moneyCount()") == 1 and game.ev("lastMoney().amount") == 500,
          "PAY-001 selling pays for the contents while the storages are still full")
    check(game.ev("#gameSells") == 1 and game.ev("gameSells[1] == P"), "PAY-001 the game's own onSell still runs")
    check(game.contents("P") == {}, "PAY-001 the game's own onSell ran after the payout (the storage is empty now)")


@test
def only_the_server_pays():
    game = silo_game()
    game.run("g_currentMission.isServer = false")
    game.sell("P")
    check(game.ev("moneyCount()") == 0 and game.logs() == [] and game.ev("notificationCount()") == 0,
          "PAY-002 on a client selling pays, logs and shows nothing")
    check(game.ev("#gameSells") == 1, "PAY-002 on a client the game's own onSell still runs")

    game = silo_game()
    game.run("M = g_currentMission; g_currentMission = nil; RecoupMoney.payOut(P); g_currentMission = M")
    check(game.ev("moneyCount()") == 0 and game.logs() == [], "PAY-002 without a mission nothing happens")


@test
def a_building_without_owner_pays_nothing():
    cases = {
        "no getOwnerFarmId": "P.getOwnerFarmId = nil",
        "farm nil": "P.farmId = nil",
        "spectator farm": "P.farmId = FarmManager.SPECTATOR_FARM_ID",
        "no owner farm": "P.farmId = FarmlandManager.NO_OWNER_FARM_ID",
    }
    for case, code in cases.items():
        game = silo_game()
        game.run(code)
        game.sell("P")
        check(game.ev("moneyCount()") == 0 and game.logs() == [] and game.ev("notificationCount()") == 0,
              f"PAY-003 {case}: nothing is paid")
    game = silo_game()
    game.run("P.farmId = 2")
    game.sell("P")
    check(game.ev("lastMoney().farmId") == 2 and game.ev("lastMoney().amount") == 500,
          "PAY-003 a building of farm 2 pays farm 2")


@test
def less_than_one_pays_nothing():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 3})}      -- 3 l x 0.30 = 0.90
    """)
    game.sell("P")
    check(game.ev("moneyCount()") == 0 and game.logs() == [] and game.ev("notificationCount()") == 0,
          "PAY-004 contents worth 0.90 pay, log and show nothing")
    game = new_game()
    game.run("""
        newStation({[FT.WHEAT] = 0.5})
        P = newPlaceable(1)
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 2})}      -- 2 l x 0.50 = 1.00
    """)
    game.sell("P")
    check(game.ev("moneyCount()") == 1 and game.ev("lastMoney().amount") == 1, "PAY-004 contents worth exactly 1 pay 1")


@test
def a_building_pays_at_most_once():
    game = silo_game()
    game.run("RecoupMoney.payOut(P); RecoupMoney.payOut(P)")
    game.sell("P")
    check(game.ev("moneyCount()") == 1, "PAY-005 a building pays once even when the payout runs three times")
    check(game.ev("P.recoupMoneyPaid") is True, "PAY-005 the building is marked as paid")

    game = new_game()
    game.run("""
        newStation({[FT.WHEAT] = 0.5})
        P = newPlaceable(1)
        S = newStorage({[FT.WHEAT] = 1})                           -- worth 0.50
        P.spec_silo = {storage = S}
        RecoupMoney.payOut(P)
        S.fillLevels = {[FT.WHEAT] = 100}
        RecoupMoney.payOut(P)
    """)
    check(game.ev("moneyCount()") == 1 and game.ev("lastMoney().amount") == 50,
          "PAY-005 a building worth less than 1 is not marked and pays when sold later with goods")


@test
def no_placeable_no_payout():
    game = silo_game()
    for arg in ("nil", "'P'", "42", "true"):
        game.run(f"RecoupMoney.payOut({arg})")  # a Lua error here fails the test
        check(game.ev("moneyCount()") == 0 and game.logs() == [] and game.ev("notificationCount()") == 0,
              f"PAY-006 payOut({arg}) does nothing")
    game.run("RecoupMoney.onPlaceableSell(nil)")
    check(game.ev("moneyCount()") == 0, "PAY-006 the onSell hook without a placeable does nothing")


@test
def money_goes_to_the_farm_as_harvest_income():
    game = silo_game()
    game.sell("P")
    m = game.ev("lastMoney()")
    check(m.amount == 500 and m.farmId == 1, "PAY-010 the owner farm gets the money")
    check(m.moneyType == "HARVEST_INCOME", f"PAY-010 the money type is HARVEST_INCOME: {m.moneyType}")
    check(m.addChange is True and m.forceShowChange is True, "PAY-010 added to the finances and shown as a change")
    game = silo_game(setup="MoneyType.HARVEST_INCOME = nil")
    game.sell("P")
    check(game.ev("lastMoney().moneyType") == "OTHER", "PAY-010 without HARVEST_INCOME the money type is OTHER")


@test
def the_server_log_lists_what_was_sold():
    game = silo_game()
    game.run("""
        P.spec_silo.storages[2] = newStorage({[FT.CHAFF] = 2500})
    """)
    game.sell("P")
    logs = game.logs()
    check(logs[0] == "RecoupMoney: sold contents of 'Big silo' (farm 1) for $800", f"PAY-020 the first log line: {logs}")
    check(logs[1:] == ["  " + f"{'Wheat':<24} {'1,000':>12} l  x $500/1000 l = $500",
                       "  " + f"{'Chaff':<24} {'2,500':>12} l  x $120/1000 l (base price) = $300"],
          f"PAY-020 one indented line per fill type, highest value first: {logs[1:]}")
    for setup in ("P = newPlaceable(1, false)", "P = newPlaceable(1); function P:getName() return nil end"):
        game = new_game()
        game.run(setup + "; P.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000})}")
        game.sell("P")
        check(game.logs()[0] == "RecoupMoney: sold contents of '?' (farm 1) for $300",
              f"PAY-020 a building without a name shows as '?': {game.logs()[:1]}")


@test
def a_log_line_has_fixed_columns():
    game = new_game()
    line = game.ev("RecoupMoney.formatLine({title = 'Wheat', fillLevel = 1234567.6, pricePerLiter = 0.4567, "
                   "atMarket = true, value = 563833.4})")
    check(line == f"{'Wheat':<24} {'1,234,568':>12} l  x $457/1000 l = $563,833", f"PAY-021 a market line: '{line}'")
    line = game.ev("RecoupMoney.formatLine({title = 'A very long fill type title', fillLevel = 12, "
                   "pricePerLiter = 0.05, atMarket = false, value = 0.6})")
    check(line == f"{'A very long fill type title'} {'12':>12} l  x $50/1000 l (base price) = $1",
          f"PAY-021 a base price line; a long title is not cut: '{line}'")


@test
def amounts_are_whole_liters_with_commas():
    game = new_game()
    cases = {"0": "0", "12": "12", "999.5": "1,000", "1234567.4": "1,234,567", "-1234": "-1,234",
             "-999999": "-999,999", "99999999999999": "99,999,999,999,999", "1e14": "1e+14"}
    for value, expected in cases.items():
        got = game.ev(f"RecoupMoney.formatNumber({value})")
        check(got == expected, f"PAY-022 {value} is shown as {expected}: {got}")


@test
def money_is_formatted_without_decimals_with_the_currency_in_front():
    game = silo_game()
    game.run("P.spec_silo.storages[2] = newStorage({[FT.CHAFF] = 2500})")
    game.ev("runConsole('rmList', '1')")
    game.sell("P")
    calls = [dict(c.items()) for c in game.ev("moneyCalls").values()]
    # rmList: building, 2 x (price, value), answer; sale: header, 2 x (price, value) in the lines, notification
    check(len(calls) == 12, f"PAY-023 every amount of money goes through formatMoney: {len(calls)} calls")
    bad = [c for c in calls if (c.get("precision"), c.get("addCurrency"), c.get("prefix")) != (0, True, True)]
    check(bad == [], f"PAY-023 formatMoney(value, 0, true, true) every time: {bad}")
    check(game.ev("lastNotification().text") == "Contents of Big silo sold for $800: Wheat 1,000 l, Chaff 2,500 l",
          f"PAY-023 the notification shows $800: {game.ev('lastNotification().text')}")


@test
def the_host_gets_a_notification():
    game = silo_game()
    game.sell("P")
    n = game.ev("lastNotification()")
    check(game.ev("notificationCount()") == 1 and n.type == "OK", "PAY-030 one OK notification")
    template = english_texts()["recoupMoney_notification"]
    check(n.text == template % ("Big silo", "$500", "Wheat 1,000 l") == "Contents of Big silo sold for $500: Wheat 1,000 l",
          f"PAY-030 the notification text: {n.text}")


@test
def the_notification_lists_three_items_then_the_rest():
    game = new_game()
    game.run("""
        newStation({[FT.WHEAT] = 1, [FT.BARLEY] = 1, [FT.CORN] = 1, [FT.MILK] = 1, [FT.FLOUR] = 1})
        P = newPlaceable(1, "Shed")
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 5000, [FT.BARLEY] = 4000, [FT.CORN] = 3000,
            [FT.MILK] = 2000, [FT.FLOUR] = 1000})}
    """)
    game.sell("P")
    text = game.ev("lastNotification().text")
    check(text == "Contents of Shed sold for $15,000: Wheat 5,000 l, Barley 4,000 l, Corn 3,000 l, 2 more",
          f"PAY-031 three items by value, then '2 more': {text}")
    game = new_game()
    game.run("""
        newStation({[FT.WHEAT] = 1, [FT.BARLEY] = 1, [FT.CORN] = 1})
        P = newPlaceable(1, "Shed")
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 5000, [FT.BARLEY] = 4000, [FT.CORN] = 3000.4})}
    """)
    game.sell("P")
    text = game.ev("lastNotification().text")
    check(text.endswith(": Wheat 5,000 l, Barley 4,000 l, Corn 3,000 l"), f"PAY-031 three items, no 'more': {text}")


@test
def no_notification_for_another_farm():
    game = silo_game()
    game.run("g_currentMission.farmId = 0")
    game.sell("P")
    check(game.ev("notificationCount()") == 0 and game.ev("lastMoney().amount") == 500,
          "PAY-032 a dedicated server (farm 0) pays without a notification")
    game = silo_game()
    game.run("g_currentMission.farmId = 2")
    game.sell("P")
    check(game.ev("notificationCount()") == 0 and game.ev("moneyCount()") == 1,
          "PAY-032 a host of another farm pays farm 1 without a notification")
    game = silo_game()
    game.run("g_currentMission.addIngameNotification = nil")
    game.sell("P")
    check(game.ev("moneyCount()") == 1, "PAY-032 without addIngameNotification the money is paid all the same")
