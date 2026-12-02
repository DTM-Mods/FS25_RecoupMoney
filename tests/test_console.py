"""Console command (docs/specs/console.md, CMD): rmList."""
from harness import check, new_game, test

FARMS = """
    newStation({[FT.WHEAT] = 0.5})
    A = newPlaceable(1, "Silo A")
    A.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000, [FT.CHAFF] = 2500})}
    E = newPlaceable(1, "Empty shed")
    E.spec_silo = {storage = newStorage({})}
    T = newPlaceable(1, "Tiny")
    T.spec_silo = {storage = newStorage({[FT.MANURE] = 2})}             -- 2 l x 0.05 = 0.10
    B = newPlaceable(2, "Silo B")
    B.spec_silo = {storage = newStorage({[FT.WHEAT] = 4000})}
"""


def farms_game():
    game = new_game()
    game.run(FARMS)
    game.clear_logs()
    return game


@test
def rmlist_is_added_and_removed():
    game = new_game(load_map=False)
    check(game.ev("consoleCommands.rmList") is None, "CMD-001 rmList is not there before a savegame loads")
    game.load_map()
    c = game.ev("consoleCommands.rmList")
    check(c is not None and c.description == "Recoup Money: what selling each placeable's contents would pay",
          "CMD-001 rmList is added with its description when a savegame loads")
    check(c.parameters == "[farmId]" and c.functionName == "consoleList"
          and game.ev("consoleCommands.rmList.target == RecoupMoney"),
          "CMD-001 rmList has the parameter hint [farmId] and runs RecoupMoney:consoleList")
    game.run("RecoupMoney:deleteMap()")
    check(game.ev("consoleCommands.rmList") is None, "CMD-001 rmList is removed when leaving the savegame")


@test
def rmlist_picks_the_farm():
    game = farms_game()
    answer = game.ev("runConsole('rmList', '2')")
    check(game.logs()[0] == "RecoupMoney - farm 2" and "Silo B: $2,000" in game.logs() and answer.startswith("1 "),
          f"CMD-002 rmList 2 lists farm 2: {game.logs()}")
    for args in ("", ", 'abc'"):
        game = farms_game()
        game.run("g_currentMission.farmId = 2")
        game.ev(f"runConsole('rmList'{args})")
        check(game.logs()[0] == "RecoupMoney - farm 2" and "Silo B: $2,000" in game.logs(),
              f"CMD-002 rmList{args} lists the player's own farm 2: {game.logs()}")


@test
def rmlist_prints_each_building_with_goods():
    game = farms_game()
    game.ev("runConsole('rmList', '1')")
    logs = game.logs()
    expected = [
        "RecoupMoney - farm 1",
        "Silo A: $800",
        "  " + game.ev("RecoupMoney.formatLine(select(2, RecoupMoney.getContentsValue(A))[1])"),
        "  " + game.ev("RecoupMoney.formatLine(select(2, RecoupMoney.getContentsValue(A))[2])"),
        "Tiny: $0",
        "  " + f"{'Manure':<24} {'2':>12} l  x $50/1000 l (base price) = $0",
    ]
    check(logs == expected, f"CMD-003 the header, then each building of farm 1 holding goods with its lines: {logs}")
    check(logs[2] == "  " + f"{'Wheat':<24} {'1,000':>12} l  x $500/1000 l = $500",
          f"CMD-003 the lines are those of PAY-021 at the prices a sale would pay: {logs[2]}")
    check(not any("Empty shed" in l or "Silo B" in l for l in logs), "CMD-003 empty buildings and other farms are left out")


@test
def rmlist_shows_a_nameless_building_as_question_mark():
    game = farms_game()
    game.run("function A:getName() return nil end")
    game.ev("runConsole('rmList', '1')")
    check(game.logs()[1] == "?: $800", f"CMD-003 a building whose name is nil shows as '?': {game.logs()[:2]}")


@test
def rmlist_answers_the_count_and_total():
    game = farms_game()
    answer = game.ev("runConsole('rmList', '1')")
    check(answer == "2 placeable(s) holding goods worth $800 in total",
          f"CMD-004 two buildings counted, the one worth less than 1 included: {answer}")


@test
def rmlist_without_placeables():
    game = new_game()
    game.run("g_currentMission.placeableSystem = nil")
    check(game.ev("runConsole('rmList')") == "No placeables", "CMD-005 without a placeable system: No placeables")


@test
def rmlist_pays_nothing():
    game = farms_game()
    game.ev("runConsole('rmList', '1')")
    check(game.ev("moneyCount()") == 0 and game.ev("A.recoupMoneyPaid") is None,
          "CMD-006 listing pays nothing and marks nothing")
    game.sell("A")
    check(game.ev("moneyCount()") == 1 and game.ev("lastMoney().amount") == 800,
          "CMD-006 selling a listed building still pays")
