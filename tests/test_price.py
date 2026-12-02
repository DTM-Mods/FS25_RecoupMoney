"""Prices (docs/specs/price.md, PRICE): what each fill type is paid at and what a building is worth."""
from harness import check, new_game, test


def price(game, ft, exclude="nil"):
    """(price per liter, at a selling point) for fill type `ft` (a Lua expression)."""
    return game.ev(f"RecoupMoney.getPricePerLiter({ft}, RecoupMoney.getSellingStations({exclude}))")


def near(a, b):
    return abs(a - b) < 1e-9


@test
def only_selling_points_in_the_price_list_count():
    game = new_game()
    game.run("""
        newStation({[FT.WHEAT] = 0.50})
        newStation({[FT.WHEAT] = 0.90}, {notSelling = true})
        newStation({[FT.WHEAT] = 0.80}, {hidden = true})
        local noAccepted = newStation({[FT.WHEAT] = 0.95})
        noAccepted.acceptedFillTypes = nil
        local noPrice = newStation({[FT.WHEAT] = 0.99})
        noPrice.getEffectiveFillTypePrice = nil
        table.insert(g_currentMission.storageSystem.stations, "not a station")
    """)
    p, at_market = price(game, "FT.WHEAT")
    check(near(p, 0.50) and at_market is True,
          f"PRICE-001 only listed selling points with accepted fill types and a price function count: {p}, {at_market}")
    check(game.ev("#RecoupMoney.getSellingStations(nil)") == 1, "PRICE-001 one of the six unloading stations is used")


@test
def the_buildings_own_selling_point_is_left_out():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        Q = newPlaceable(1)
        newStation({[FT.WHEAT] = 2.00}, {placeable = P})
        newStation({[FT.WHEAT] = 0.50})
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000})}
        Q.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000})}
    """)
    p, _ = price(game, "FT.WHEAT", "P")
    check(near(p, 0.50), f"PRICE-002 valuing P leaves out P's own selling point: {p}")
    p, _ = price(game, "FT.WHEAT", "Q")
    check(near(p, 2.00), f"PRICE-002 another building's selling point counts: {p}")
    check(game.ev("(RecoupMoney.getContentsValue(P))") == 500, "PRICE-002 P's contents are paid at the other price")


@test
def without_a_storage_system_the_base_price_pays():
    for setup in ("g_currentMission.storageSystem = nil",
                  "g_currentMission.storageSystem = {stations = {}}"):
        game = new_game()
        game.run(setup)
        game.run("""
            P = newPlaceable(1)
            P.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000})}
        """)
        check(game.ev("#RecoupMoney.getSellingStations(P)") == 0, f"PRICE-003 no selling point ({setup})")
        total, lines = game.ev("RecoupMoney.getContentsValue(P)")
        check(total == 300 and lines[1].atMarket is False,
              f"PRICE-003 the base price 0.30 pays ({setup}): {total}")


@test
def the_best_price_pays():
    game = new_game()
    game.run("""
        asked = {}
        for i, pr in ipairs({0.40, 0.70, 0.60}) do
            local s = newStation({[FT.WHEAT] = pr})
            s.name = "S" .. i
        end
        local other = newStation({[FT.BARLEY] = 3.00})
        for _, s in ipairs(g_currentMission.storageSystem.stations) do
            local get = s.getEffectiveFillTypePrice
            s.getEffectiveFillTypePrice = function(self, ft) asked[#asked + 1] = ft return get(self, ft) end
        end
    """)
    p, at_market = price(game, "FT.WHEAT")
    check(near(p, 0.70) and at_market is True, f"PRICE-010 the highest price of three selling points: {p}")
    asked = list(game.ev("asked").values())
    check(asked == [game.ev("FT.WHEAT")] * 3, f"PRICE-011 the selling point that doesn't buy wheat is not asked: {asked}")


@test
def prices_that_do_not_count():
    game = new_game()
    game.run("""
        local s = newStation({[FT.WHEAT] = 5.00})
        s.acceptedFillTypes[FT.WHEAT] = nil           -- has a price but doesn't accept wheat
        newStation({[FT.WHEAT] = "1.50"})
        newStation({[FT.WHEAT] = 0})
        newStation({[FT.WHEAT] = -1})
        newStation({[FT.BARLEY] = 0}); newStation({[FT.BARLEY] = 0.25})
    """)
    p, at_market = price(game, "FT.WHEAT")
    check(near(p, 0.30) and at_market is False,
          f"PRICE-011 not accepted, text, 0 and negative prices don't count: the base price pays: {p}, {at_market}")
    p, at_market = price(game, "FT.BARLEY")
    check(near(p, 0.25) and at_market is True, f"PRICE-011 a price of 0 beside a real one: the real one: {p}")


@test
def base_price_sources():
    game = new_game()
    game.run("g_currentMission.economyManager.prices[FT.WHEAT] = 0.33")
    p, at_market = price(game, "FT.WHEAT")
    check(near(p, 0.33) and at_market is False, f"PRICE-020 the economy manager's price first: {p}")
    p, _ = price(game, "FT.BARLEY")
    check(near(p, 0.28), f"PRICE-020 the fill type's pricePerLiter when the economy manager returns nil: {p}")
    game.run("g_currentMission.economyManager.prices[FT.BARLEY] = 'expensive'")
    p, _ = price(game, "FT.BARLEY")
    check(near(p, 0.28), f"PRICE-020 the fill type's pricePerLiter when the economy manager returns no number: {p}")
    game.run("g_currentMission.economyManager = {}")
    p, _ = price(game, "FT.WHEAT")
    check(near(p, 0.30), f"PRICE-020 the fill type's pricePerLiter without getPricePerLiter: {p}")
    game.run("g_currentMission.economyManager = nil")
    p, _ = price(game, "FT.WHEAT")
    check(near(p, 0.30), f"PRICE-020 the fill type's pricePerLiter without an economy manager: {p}")
    p, _ = price(game, "FT.NOPRICE")
    check(p == 0, f"PRICE-020 a fill type without a price pays 0: {p}")


@test
def negative_and_unknown_pay_nothing():
    game = new_game()
    p, at_market = price(game, "FT.NEGATIVE")
    check(p == 0 and at_market is False, f"PRICE-021 a negative base price pays 0: {p}")
    game.run("g_currentMission.economyManager.prices[FT.WHEAT] = -2")
    p, _ = price(game, "FT.WHEAT")
    check(p == 0, f"PRICE-021 a negative economy price pays 0: {p}")
    game.run("g_currentMission.economyManager.prices[50] = 9")
    p, _ = price(game, "50")
    check(p == 0, f"PRICE-021 a fill type the fill type manager doesn't know has a base price of 0: {p}")
    game.run("newStation({[50] = 0.75})")
    p, at_market = price(game, "50")
    check(near(p, 0.75) and at_market is True,
          f"PRICE-021 a selling point that buys an unknown fill type still pays its price: {p}, {at_market}")


@test
def unsold_goods_without_base_price_option():
    game = new_game()
    check(game.rm.PAY_UNSOLD_AT_BASE_PRICE is True, "PRICE-022 PAY_UNSOLD_AT_BASE_PRICE is true as shipped")
    game.run("newStation({[FT.WHEAT] = 0.5}); RecoupMoney.PAY_UNSOLD_AT_BASE_PRICE = false")
    p, at_market = price(game, "FT.BARLEY")
    check(p == 0 and at_market is False, f"PRICE-022 set to false, unsold goods pay nothing: {p}")
    p, _ = price(game, "FT.WHEAT")
    check(near(p, 0.5), f"PRICE-022 set to false, goods a selling point buys still pay: {p}")


@test
def value_and_total():
    game = new_game()
    check(game.rm.PAYOUT_FACTOR == 1.0, "PRICE-030 the payout share is 1.0 as shipped")
    game.run("""
        newStation({[FT.WHEAT] = 0.5})
        P = newPlaceable(1)
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 1000, [FT.BARLEY] = 333})}
    """)
    total, lines = game.ev("RecoupMoney.getContentsValue(P)")
    by_title = {lines[i].title: lines[i] for i in lines}
    check(near(by_title["Wheat"].value, 500) and near(by_title["Barley"].value, 333 * 0.28),
          "PRICE-030 a line's value is amount x price per liter")
    check(total == 593, f"PRICE-030 the total 500 + 93.24 is rounded down to 593: {total}")
    game.run("RecoupMoney.PAYOUT_FACTOR = 0.5")
    total, lines = game.ev("RecoupMoney.getContentsValue(P)")
    check(total == 296, f"PRICE-030 the payout share scales every value: {total}")


@test
def lines_sorted_by_value_then_title():
    game = new_game()
    game.run("""
        newStation({[FT.WHEAT] = 1, [FT.BARLEY] = 1, [FT.CORN] = 1, [FT.MILK] = 1, [FT.NOTITLE] = 1, [FT.FLOUR] = 2})
        P = newPlaceable(1)
        P.spec_silo = {storage = newStorage({[FT.WHEAT] = 100, [FT.CORN] = 100, [FT.BARLEY] = 100,
            [FT.MILK] = 300, [FT.NOTITLE] = 50, [FT.FLOUR] = 100, [50] = 1000})}
    """)
    total, lines = game.ev("RecoupMoney.getContentsValue(P)")
    titles = [lines[i].title for i in range(1, len(lines) + 1)]
    check(titles == ["Milk", "Flour", "Barley", "Corn", "Wheat", "NOTITLE", "50"],
          f"PRICE-031 highest value first, equal values A to Z: {titles}")
    check(lines[6].fillTypeIndex == game.ev("FT.NOTITLE") and lines[7].fillTypeIndex == 50,
          "PRICE-031 a fill type without title shows its name, an unknown one its index")
