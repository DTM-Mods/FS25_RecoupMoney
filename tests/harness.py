"""A small stand-in for Farming Simulator 25, enough to run Recoup Money's real script offline.

The shipped script (scripts/RecoupMoney.lua, the one modDesc.xml loads) is loaded unchanged into Lua 5.1 (the lupa
package) on top of stubs for the engine globals it touches: the mission (money, notifications, farm), the storage
system with its selling points, the economy manager, the fill type manager, texts and the console. The English
texts come from the real modDesc.xml.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
Set RECOUP_MOD_ROOT to run the tests against a copy of the mod (the mutation check does).
"""
import os
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(os.environ.get("RECOUP_MOD_ROOT") or pathlib.Path(__file__).resolve().parent.parent)
SCRIPT = "scripts/RecoupMoney.lua"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped file is never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def moddesc():
    return ET.parse(ROOT / "modDesc.xml").getroot()


def english_texts():
    return {t.get("name"): t.findtext("en") for t in moddesc().find("l10n")}


GAME = r"""
logs = {}
function print(s) logs[#logs + 1] = tostring(s) end
function logged(text)
    for _, l in ipairs(logs) do if string.find(l, text, 1, true) then return l end end
    return nil
end

g_currentModName = "FS25_RecoupMoney"

-- GIANTS' Utils: prepended runs the new function first, then the old one; appended the other way around
Utils = {
    prependedFunction = function(old, new)
        if old ~= nil then return function(...) new(...) return old(...) end end
        return new
    end,
    appendedFunction = function(old, new)
        if old ~= nil then return function(...) local r = old(...) new(...) return r end end
        return new
    end,
}

-- The game's own Placeable.onSell: it records the call and empties the storages, as selling does in the game
gameSells = {}
Placeable = {}
function Placeable.onSell(self)
    gameSells[#gameSells + 1] = self
    for key, spec in pairs(self) do
        if type(key) == "string" and string.sub(key, 1, 5) == "spec_" and type(spec) == "table" then
            if type(spec.storage) == "table" then spec.storage.fillLevels = {} end
            for _, s in pairs(spec.storages or {}) do s.fillLevels = {} end
        end
    end
end

listeners = {}
function addModEventListener(l) listeners[#listeners + 1] = l end
consoleCommands = {}
function addConsoleCommand(name, description, functionName, target, parameters)
    consoleCommands[name] = {description = description, functionName = functionName, target = target,
        parameters = parameters}
end
function removeConsoleCommand(name) consoleCommands[name] = nil end
function runConsole(name, ...)
    local c = consoleCommands[name]
    return c.target[c.functionName](c.target, ...)
end

-- ids and types; the two "no farm" ids are both 0 in the game, here they differ so each check is tested on its own
FillType = {UNKNOWN = 0}
FarmManager = {SPECTATOR_FARM_ID = 0}
FarmlandManager = {NO_OWNER_FARM_ID = 99}
MoneyType = {HARVEST_INCOME = "HARVEST_INCOME", OTHER = "OTHER"}
FSBaseMission = {INGAME_NOTIFICATION_OK = "OK", INGAME_NOTIFICATION_CRITICAL = "CRITICAL"}
BunkerSilo = {STATE_FILL = 0, STATE_CLOSED = 1, STATE_FERMENTED = 2, STATE_DRAIN = 3}

-- fill types: base price per liter in pricePerLiter
FILL_TYPES, FT = {}, {}
local defs = {
    {"WHEAT", "Wheat", 0.30}, {"BARLEY", "Barley", 0.28}, {"MILK", "Milk", 0.80}, {"STRAW", "Straw", 0.10},
    {"MANURE", "Manure", 0.05}, {"CHAFF", "Chaff", 0.12}, {"SILAGE", "Silage", 0.20}, {"CORN", "Corn", 0.35},
    {"CANOLA", "Canola", 0.60}, {"FORAGE", "Forage", 0.15}, {"FLOUR", "Flour", 0.90},
    {"NOTITLE", nil, 0.40}, {"NOPRICE", "No price", nil}, {"NEGATIVE", "Negative", -0.5},
}
for i, d in ipairs(defs) do
    FILL_TYPES[i] = {index = i, name = d[1], title = d[2], pricePerLiter = d[3]}
    FT[d[1]] = i
end
g_fillTypeManager = {}
function g_fillTypeManager:getFillTypeByIndex(i) return FILL_TYPES[i] end

-- texts (filled from modDesc.xml) and money: a comma every three digits, `precision` decimals, the currency "$"
-- in front only when asked for with addCurrency and prefixCurrencySymbol both true ("1,000 $" when not prefixed,
-- no symbol when addCurrency is false). Every call is recorded in moneyCalls.
g_i18n = {texts = {}}
moneyCalls = {}
function g_i18n:getText(key) return self.texts[key] or ("Missing '" .. tostring(key) .. "'") end
function g_i18n:formatMoney(v, precision, addCurrency, prefixCurrencySymbol)
    moneyCalls[#moneyCalls + 1] = {value = v, precision = precision, addCurrency = addCurrency,
        prefix = prefixCurrencySymbol}
    precision = precision or 2
    local s = string.format("%." .. precision .. "f", v)
    local whole, decimals = string.match(s, "^(-?%d+)(.*)$")
    while true do
        local k
        whole, k = string.gsub(whole, "^(-?%d+)(%d%d%d)", "%1,%2")
        if k == 0 then break end
    end
    if addCurrency == false then return whole .. decimals end
    if prefixCurrencySymbol == true then return "$" .. whole .. decimals end
    return whole .. decimals .. " $"
end

-- GIANTS' classes and events, as far as the script uses them
function Class(members, baseClass)
    if baseClass ~= nil then setmetatable(members, {__index = baseClass}) end
    return {__index = members}
end
Event = {}
function Event.new(mt) return setmetatable({}, mt) end
eventClasses = {}
function InitEventClass(class, name) eventClasses[name] = class end

-- network streams: every write is recorded as {kind, value} in streams[id], and must be a whole number in the
-- kind's range; reads take the entries back in order and fail on another kind
streams, streamReads = {}, {}
local RANGES = {UInt8 = {0, 255}, UInt16 = {0, 65535}, Int32 = {-2147483648, 2147483647}}
for _, kind in ipairs({"UInt8", "UInt16", "Int32", "String"}) do
    _G["streamWrite" .. kind] = function(id, v)
        local r = RANGES[kind]
        if r ~= nil and (type(v) ~= "number" or v ~= math.floor(v) or v < r[1] or v > r[2]) then
            error("streamWrite" .. kind .. ": " .. tostring(v) .. " does not fit")
        end
        if r == nil and type(v) ~= "string" then error("streamWriteString: " .. type(v)) end
        streams[id] = streams[id] or {}
        table.insert(streams[id], {kind = kind, value = v})
    end
    _G["streamRead" .. kind] = function(id)
        local n = (streamReads[id] or 0) + 1
        streamReads[id] = n
        local e = (streams[id] or {})[n]
        if e == nil or e.kind ~= kind then
            error("streamRead" .. kind .. ": the stream has " .. tostring(e ~= nil and e.kind or "nothing"))
        end
        return e.value
    end
end
-- the connection to the server as a client sees it, and to a client as the server sees it
SERVER_CONNECTION = {getIsServer = function() return true end}
CLIENT_CONNECTION = {getIsServer = function() return false end}

-- the server's network: broadcast events are recorded
broadcasts = {}
g_server = {}
function g_server:broadcastEvent(event, sendLocal)
    broadcasts[#broadcasts + 1] = {event = event, sendLocal = sendLocal}
end

-- the mission
g_currentMission = {
    isServer = true,
    farmId = 1,
    moneyAdded = {},
    notifications = {},
    storageSystem = {stations = {}},
    economyManager = {prices = {}},
    placeableSystem = {placeables = {}},
}
function g_currentMission:getIsServer() return self.isServer end
function g_currentMission:getFarmId() return self.farmId end
function g_currentMission:addMoney(amount, farmId, moneyType, addChange, forceShowChange)
    self.moneyAdded[#self.moneyAdded + 1] = {amount = amount, farmId = farmId, moneyType = moneyType,
        addChange = addChange, forceShowChange = forceShowChange}
end
function g_currentMission:addIngameNotification(notificationType, text)
    self.notifications[#self.notifications + 1] = {type = notificationType, text = text}
end
function g_currentMission.storageSystem:getUnloadingStations() return self.stations end
-- the economy manager's price: a fill type it has a price for, nil otherwise
function g_currentMission.economyManager:getPricePerLiter(ft) return self.prices[ft] end

-- a selling point that accepts every fill type in `prices` (price per liter); opts: notSelling, hidden, placeable
function newStation(prices, opts)
    opts = opts or {}
    local s = {prices = prices, acceptedFillTypes = {}, isSellingPoint = not opts.notSelling,
        hideFromPricesMenu = opts.hidden, owningPlaceable = opts.placeable}
    for ft, _ in pairs(prices) do s.acceptedFillTypes[ft] = true end
    function s:getEffectiveFillTypePrice(ft) return self.prices[ft] end
    local list = g_currentMission.storageSystem.stations
    list[#list + 1] = s
    return s
end

-- a storage with fill levels (fill type index -> liters), read through getFillLevels() unless `plain`
function newStorage(levels, plain)
    local s = {fillLevels = levels}
    if not plain then
        function s:getFillLevels() return self.fillLevels end
    end
    return s
end

-- a placeable of a farm, with a name unless name == false
function newPlaceable(farmId, name)
    local p = {farmId = farmId}
    function p:getOwnerFarmId() return self.farmId end
    if name ~= false then
        p.placeableName = name or "Test building"
        function p:getName() return self.placeableName end
    end
    local list = g_currentMission.placeableSystem.placeables
    list[#list + 1] = p
    return p
end

-- what the script computes, as plain values for Python
function contentsOf(p)
    local c = RecoupMoney.getContents(p)
    local out = {}
    for ft, l in pairs(c) do out[FILL_TYPES[ft] ~= nil and FILL_TYPES[ft].name or tostring(ft)] = l end
    return out
end
function moneyCount() return #g_currentMission.moneyAdded end
function lastMoney() return g_currentMission.moneyAdded[#g_currentMission.moneyAdded] end
function notificationCount() return #g_currentMission.notifications end
function lastNotification() return g_currentMission.notifications[#g_currentMission.notifications] end
"""


class Game:
    """One machine with the mod loaded."""

    def __init__(self, lua):
        self.lua = lua
        self.g = lua.globals()
        self.rm = self.g.RecoupMoney

    def run(self, code):
        return self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def logs(self):
        return list(self.ev("logs").values())

    def clear_logs(self):
        self.run("logs = {}")

    def logged(self, text):
        return self.g.logged(text)

    def contents(self, placeable):
        return dict(self.ev(f"contentsOf({placeable})").items())

    def load_map(self):
        self.run("RecoupMoney:loadMap('map')")

    def sell(self, placeable):
        """The game sells the placeable: its (hooked) onSell runs."""
        self.run(f"Placeable.onSell({placeable})")


def new_client(farm_id, setup=None):
    """A player's game in multiplayer (not the server), its player on farm `farm_id`."""
    client = new_game(setup=setup)
    client.run(f"g_currentMission.isServer = false; g_currentMission.farmId = {farm_id}; g_server = nil")
    return client


def send_broadcast(server, client, n=1, connection="SERVER_CONNECTION"):
    """The server's n-th broadcast event goes over the network: written into a stream on the server, read back on
    the client from `connection`. Returns the stream as a list of (kind, value)."""
    server.run(f"streams[{n}] = nil; broadcasts[{n}].event:writeStream({n}, nil)")
    entries = [(e.kind, e.value) for e in server.ev(f"streams[{n}] or {{}}").values()]
    client.run(f"streams[{n}] = {{}}; streamReads[{n}] = 0")
    stream = client.ev(f"streams[{n}]")
    for i, (kind, value) in enumerate(entries, 1):
        stream[i] = client.lua.table_from({"kind": kind, "value": value})
    client.run(f"local e = RecoupMoneyNotificationEvent.emptyNew(); e:readStream({n}, {connection})")
    check(client.ev(f"streamReads[{n}]") == len(entries), "the client reads the whole stream")
    return entries


def load_script(lua, rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    src = CONTINUE_RE.sub("do end", src)
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end fn() end")
    run(src, "@" + rel)


def new_game(load_map=True, setup=None):
    """A fresh game with the mod loaded. `setup` is Lua run after the stubs and before the mod's script."""
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(GAME)
    texts = lua.eval("g_i18n.texts")
    for key, value in english_texts().items():
        texts[key] = value
    if setup:
        lua.execute(setup)
    load_script(lua, SCRIPT)
    game = Game(lua)
    if load_map:
        game.load_map()
    return game
