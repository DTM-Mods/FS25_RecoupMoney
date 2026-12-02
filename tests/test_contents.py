"""Building contents (docs/specs/contents.md, CONT): what counts as the goods stored in a building."""
from harness import check, new_game, test


@test
def storages_of_every_specialization_count():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        P.spec_silo = {storages = {newStorage({[FT.WHEAT] = 100}), newStorage({[FT.BARLEY] = 200})}}
        P.spec_siloExtension = {storage = newStorage({[FT.CORN] = 300})}
        P.spec_productionPoint = {productionPoint = {storage = newStorage({[FT.FLOUR] = 400})}}
        P.spec_manureHeap = {manureHeap = newStorage({[FT.MANURE] = 500})}
        P.spec_myModStore = {storages = {extra = newStorage({[FT.CANOLA] = 600})}}
        -- storages outside a spec_ table, or under a spec_ key that is no table, are not read
        P.storage = newStorage({[FT.MILK] = 700})
        P.mySpecStore = {storage = newStorage({[FT.STRAW] = 800})}
        P.spec_text = "spec_ but no table"
        P.spec_nothing = {}
        -- fields whose key is not text are skipped (and don't stop the others from being read)
        P[1] = {storage = newStorage({[FT.SILAGE] = 900})}
        P[true] = {storage = newStorage({[FT.SILAGE] = 900})}
        P[{}] = {storage = newStorage({[FT.SILAGE] = 900})}
    """)
    c = game.contents("P")
    check(c == {"WHEAT": 100, "BARLEY": 200, "CORN": 300, "FLOUR": 400, "MANURE": 500, "CANOLA": 600},
          f"CONT-001 storage, storages, productionPoint.storage and manureHeap of every spec_ table count, nothing else "
          f"(keys that are not text are skipped): {c}")


@test
def a_storage_reads_get_fill_levels_then_fill_levels():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        local viaGetter = newStorage({[FT.WHEAT] = 100})
        viaGetter.fillLevels = {[FT.BARLEY] = 999}            -- the getter wins over the table
        function viaGetter:getFillLevels() return {[FT.WHEAT] = 100} end
        local getterReturnsNil = newStorage({[FT.CORN] = 300})
        function getterReturnsNil:getFillLevels() return nil end
        local plain = newStorage({[FT.MILK] = 400}, true)
        local neither = {}
        P.spec_a = {storage = viaGetter}
        P.spec_b = {storage = getterReturnsNil}
        P.spec_c = {storages = {plain, neither, 42, "text"}}
        P.spec_d = {storage = "not a table"}
    """)
    c = game.contents("P")
    check(c.get("WHEAT") == 100 and "BARLEY" not in c, f"CONT-002 getFillLevels() is read before fillLevels: {c}")
    check(c.get("CORN") == 300, f"CONT-002 fillLevels is read when getFillLevels() returns no table: {c}")
    check(c.get("MILK") == 400, f"CONT-002 a storage without getFillLevels uses its fillLevels: {c}")
    check(c == {"WHEAT": 100, "CORN": 300, "MILK": 400},
          f"CONT-002 storages without fill levels and entries that are no table add nothing: {c}")


@test
def a_shared_storage_counts_once():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        local shared = newStorage({[FT.MILK] = 1000, [FT.STRAW] = 50})
        P.spec_husbandryMilk = {storage = shared}
        P.spec_husbandryStraw = {storage = shared}
        P.spec_husbandryPallets = {storages = {shared}}
    """)
    c = game.contents("P")
    check(c == {"MILK": 1000, "STRAW": 50}, f"CONT-003 a storage several specializations point at counts once: {c}")


@test
def one_fill_type_in_several_storages_adds_up():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        P.spec_silo = {storages = {newStorage({[FT.WHEAT] = 100}), newStorage({[FT.WHEAT] = 250})}}
        P.spec_siloExtension = {storage = newStorage({[FT.WHEAT] = 1000.5})}
    """)
    c = game.contents("P")
    check(c == {"WHEAT": 1350.5}, f"CONT-004 the same fill type in three storages is one amount: {c}")


@test
def small_and_invalid_amounts_are_left_out():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        P.spec_silo = {storage = newStorage({
            [FT.WHEAT] = 0.5,            -- 0.5 l is not above 0.5 l
            [FT.BARLEY] = 0.51,
            [FT.CORN] = -20,
            [FT.MILK] = "100",           -- not a number
            [FillType.UNKNOWN] = 100,
            text = 100,                  -- fill type key that is no number
        })}
    """)
    c = game.contents("P")
    check(c == {"BARLEY": 0.51}, f"CONT-010 only a known numeric fill type above 0.5 l counts: {c}")


@test
def trough_feed_counts_without_a_food_storage():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        P.spec_husbandryFood = {fillLevels = {[FT.FORAGE] = 500, [FT.STRAW] = 0.2}}
        Q = newPlaceable(1)
        Q.spec_husbandryFood = {storage = newStorage({[FT.STRAW] = 80}), fillLevels = {[FT.FORAGE] = 500}}
    """)
    c = game.contents("P")
    check(c == {"FORAGE": 500}, f"CONT-020 trough feed counts when the food spec has no storage: {c}")
    c = game.contents("Q")
    check(c == {"STRAW": 80}, f"CONT-020 with a food storage only that storage counts, once: {c}")


@test
def bunker_silo_counts_chaff_then_silage():
    game = new_game()
    states = {"STATE_FILL": "CHAFF", "STATE_CLOSED": "CHAFF", "STATE_FERMENTED": "SILAGE", "STATE_DRAIN": "SILAGE"}
    for state, expected in states.items():
        game.run(f"""
            P = newPlaceable(1)
            P.spec_bunkerSilo = {{bunkerSilo = {{fillLevel = 30000, inputFillType = FT.CHAFF,
                outputFillType = FT.SILAGE, state = BunkerSilo.{state}}}}}
        """)
        c = game.contents("P")
        check(c == {expected: 30000}, f"CONT-030 a bunker silo in {state} counts as {expected}: {c}")


@test
def bunker_silo_without_state_or_class():
    game = new_game()
    game.run("""
        P = newPlaceable(1)
        P.spec_bunkerSilo = {bunkerSilo = {fillLevel = 100, inputFillType = FT.CHAFF, outputFillType = FT.SILAGE}}
        Q = newPlaceable(1)
        Q.spec_bunkerSilo = {bunkerSilo = {fillLevel = "100", inputFillType = FT.CHAFF, outputFillType = FT.SILAGE,
            state = BunkerSilo.STATE_FERMENTED}}
        R = newPlaceable(1)
        R.spec_bunkerSilo = {}
    """)
    check(game.contents("P") == {"CHAFF": 100}, "CONT-031 a bunker silo without a state counts as its input fill type")
    check(game.contents("Q") == {}, "CONT-031 a bunker silo whose fill level is no number adds nothing")
    check(game.contents("R") == {}, "CONT-031 a bunker silo spec without a bunker silo adds nothing")

    game = new_game(setup="BunkerSilo = nil")
    game.run("""
        P = newPlaceable(1)
        P.spec_bunkerSilo = {bunkerSilo = {fillLevel = 100, inputFillType = FT.CHAFF, outputFillType = FT.SILAGE,
            state = 2}}
    """)
    check(game.contents("P") == {"CHAFF": 100},
          "CONT-031 without the BunkerSilo class a fermented bunker silo counts as its input fill type")
