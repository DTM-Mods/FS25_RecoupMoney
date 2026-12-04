-- RecoupMoney
-- When a placeable is sold, pays its owner the market value of everything still stored in it: silos, silo
-- extensions, production points, animal storages and feed, manure heaps, bunker silos and any mod placeable that
-- keeps its goods in a standard storage.
-- Each fill type is paid at the best price any selling point currently offers (the same prices the game's price
-- list shows), or at the base price when no selling point buys it.
-- Console commands: rmList

RecoupMoney = {}
RecoupMoney.MOD_NAME = g_currentModName

-- Share of the market value that is paid out (1 = 100 %)
RecoupMoney.PAYOUT_FACTOR = 1.0
-- Pay the base price for goods no selling point buys (chaff, manure, ...); false pays nothing for them
RecoupMoney.PAY_UNSOLD_AT_BASE_PRICE = true
-- Smaller amounts (liters) are ignored
RecoupMoney.MIN_FILL_LEVEL = 0.5
-- Fill types listed by name in the sale notification, the rest go to the log
RecoupMoney.NOTIFICATION_MAX_ITEMS = 3

-- ---------------------------------------------------------------------------------------------
-- Contents
-- ---------------------------------------------------------------------------------------------

-- fillTypeIndex -> liters of a Storage (or anything shaped like one), nil if it has no fill levels
function RecoupMoney.getStorageFillLevels(storage)
    if type(storage) ~= "table" then
        return nil
    end
    if type(storage.getFillLevels) == "function" then
        local fillLevels = storage:getFillLevels()
        if type(fillLevels) == "table" then
            return fillLevels
        end
    end
    if type(storage.fillLevels) == "table" then
        return storage.fillLevels
    end
    return nil
end

-- Everything stored in a placeable: fillTypeIndex -> liters
function RecoupMoney.getContents(placeable)
    local contents = {}
    local seenStorages = {}

    local function addFillLevel(fillTypeIndex, fillLevel)
        if type(fillTypeIndex) == "number" and fillTypeIndex ~= FillType.UNKNOWN
            and type(fillLevel) == "number" and fillLevel > RecoupMoney.MIN_FILL_LEVEL then
            contents[fillTypeIndex] = (contents[fillTypeIndex] or 0) + fillLevel
        end
    end

    -- Several specializations can point at the same storage (husbandry milk, straw, manure...), count it once
    local function addStorage(storage)
        if type(storage) ~= "table" or seenStorages[storage] then
            return
        end
        seenStorages[storage] = true
        local fillLevels = RecoupMoney.getStorageFillLevels(storage)
        if fillLevels ~= nil then
            for fillTypeIndex, fillLevel in pairs(fillLevels) do
                addFillLevel(fillTypeIndex, fillLevel)
            end
        end
    end

    -- Silos (storages), silo extensions and husbandries (storage), production points (productionPoint.storage),
    -- manure heaps (manureHeap), and mod specializations that follow the same layout
    for key, spec in pairs(placeable) do
        if type(key) == "string" and key:sub(1, 5) == "spec_" and type(spec) == "table" then
            addStorage(spec.storage)
            if type(spec.storages) == "table" then
                for _, storage in pairs(spec.storages) do
                    addStorage(storage)
                end
            end
            if type(spec.productionPoint) == "table" then
                addStorage(spec.productionPoint.storage)
            end
            addStorage(spec.manureHeap)
        end
    end

    -- Feed in the trough is kept by the specialization itself, not in a storage
    local foodSpec = placeable.spec_husbandryFood
    if foodSpec ~= nil and foodSpec.storage == nil and type(foodSpec.fillLevels) == "table" then
        for fillTypeIndex, fillLevel in pairs(foodSpec.fillLevels) do
            addFillLevel(fillTypeIndex, fillLevel)
        end
    end

    -- Bunker silo: chaff until it has fermented, silage after
    local bunkerSilo = placeable.spec_bunkerSilo ~= nil and placeable.spec_bunkerSilo.bunkerSilo or nil
    if type(bunkerSilo) == "table" and type(bunkerSilo.fillLevel) == "number" then
        local fillTypeIndex = bunkerSilo.inputFillType
        if BunkerSilo ~= nil and bunkerSilo.state ~= nil
            and (bunkerSilo.state == BunkerSilo.STATE_FERMENTED or bunkerSilo.state == BunkerSilo.STATE_DRAIN) then
            fillTypeIndex = bunkerSilo.outputFillType
        end
        addFillLevel(fillTypeIndex, bunkerSilo.fillLevel)
    end

    return contents
end

-- ---------------------------------------------------------------------------------------------
-- Prices
-- ---------------------------------------------------------------------------------------------

-- Selling points listed in the game's price list, except the ones belonging to the placeable being valued
function RecoupMoney.getSellingStations(excludePlaceable)
    local stations = {}
    local storageSystem = g_currentMission.storageSystem
    if storageSystem == nil or storageSystem.getUnloadingStations == nil then
        return stations
    end
    for _, station in pairs(storageSystem:getUnloadingStations()) do
        if type(station) == "table" and station.isSellingPoint and not station.hideFromPricesMenu
            and station.acceptedFillTypes ~= nil and station.getEffectiveFillTypePrice ~= nil
            and (excludePlaceable == nil or station.owningPlaceable ~= excludePlaceable) then
            table.insert(stations, station)
        end
    end
    return stations
end

function RecoupMoney.getBasePricePerLiter(fillTypeIndex)
    -- the economy manager looks the fill type up and needs it to exist
    local fillType = g_fillTypeManager:getFillTypeByIndex(fillTypeIndex)
    if fillType == nil then
        return 0
    end
    local economyManager = g_currentMission.economyManager
    if economyManager ~= nil and economyManager.getPricePerLiter ~= nil then
        local price = economyManager:getPricePerLiter(fillTypeIndex)
        if type(price) == "number" then
            return price
        end
    end
    return fillType.pricePerLiter or 0
end

-- Best current price per liter and whether a selling point offers it (false = base price fallback)
function RecoupMoney.getPricePerLiter(fillTypeIndex, stations)
    local bestPrice = 0
    for _, station in ipairs(stations) do
        if station.acceptedFillTypes[fillTypeIndex] then
            local price = station:getEffectiveFillTypePrice(fillTypeIndex)
            if type(price) == "number" and price > bestPrice then
                bestPrice = price
            end
        end
    end
    if bestPrice > 0 then
        return bestPrice, true
    end
    if RecoupMoney.PAY_UNSOLD_AT_BASE_PRICE then
        return math.max(RecoupMoney.getBasePricePerLiter(fillTypeIndex), 0), false
    end
    return 0, false
end

function RecoupMoney.getFillTypeTitle(fillTypeIndex)
    local fillType = g_fillTypeManager:getFillTypeByIndex(fillTypeIndex)
    if fillType == nil then
        return tostring(fillTypeIndex)
    end
    return fillType.title or fillType.name
end

-- Total payout for a placeable's contents and the lines it is made of, highest value first:
-- {fillTypeIndex, title, fillLevel, pricePerLiter, atMarket, value}
function RecoupMoney.getContentsValue(placeable)
    local stations = RecoupMoney.getSellingStations(placeable)
    local lines = {}
    local total = 0

    for fillTypeIndex, fillLevel in pairs(RecoupMoney.getContents(placeable)) do
        local pricePerLiter, atMarket = RecoupMoney.getPricePerLiter(fillTypeIndex, stations)
        local value = fillLevel * pricePerLiter * RecoupMoney.PAYOUT_FACTOR
        total = total + value
        table.insert(lines, {fillTypeIndex = fillTypeIndex, title = RecoupMoney.getFillTypeTitle(fillTypeIndex),
            fillLevel = fillLevel, pricePerLiter = pricePerLiter, atMarket = atMarket, value = value})
    end

    table.sort(lines, function(a, b)
        if a.value ~= b.value then
            return a.value > b.value
        end
        return a.title < b.title
    end)

    return math.floor(total), lines
end

-- ---------------------------------------------------------------------------------------------
-- Selling
-- ---------------------------------------------------------------------------------------------

function RecoupMoney.formatNumber(value)
    local str = tostring(math.floor(value + 0.5))
    local sign, digits = str:match("^(-?)(%d+)$")
    if digits == nil then
        return str
    end
    digits = digits:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
    return sign .. digits
end

function RecoupMoney.formatLine(line)
    return string.format("%-24s %12s l  x %s/1000 l%s = %s", line.title, RecoupMoney.formatNumber(line.fillLevel),
        g_i18n:formatMoney(line.pricePerLiter * 1000, 0, true, true), line.atMarket and "" or " (base price)",
        g_i18n:formatMoney(line.value, 0, true, true))
end

function RecoupMoney.getMoneyType()
    return MoneyType.HARVEST_INCOME or MoneyType.OTHER
end

-- Server only: runs just before the placeable's own onSell, while its storages are still full
function RecoupMoney.payOut(placeable)
    if type(placeable) ~= "table" or placeable.recoupMoneyPaid or g_currentMission == nil or not g_currentMission:getIsServer() then
        return
    end
    if placeable.getOwnerFarmId == nil then
        return
    end

    local farmId = placeable:getOwnerFarmId()
    if farmId == nil or farmId == FarmManager.SPECTATOR_FARM_ID or farmId == FarmlandManager.NO_OWNER_FARM_ID then
        return
    end

    local total, lines = RecoupMoney.getContentsValue(placeable)
    if total < 1 then
        return
    end
    placeable.recoupMoneyPaid = true

    g_currentMission:addMoney(total, farmId, RecoupMoney.getMoneyType(), true, true)

    local name = placeable.getName ~= nil and placeable:getName() or "?"
    print(string.format("RecoupMoney: sold contents of '%s' (farm %d) for %s", name, farmId, g_i18n:formatMoney(total, 0, true, true)))
    for _, line in ipairs(lines) do
        print("  " .. RecoupMoney.formatLine(line))
    end

    -- the notification: here for the host's own farm, and on every player's game of the owner farm (multiplayer)
    local data = RecoupMoney.getNotificationData(farmId, name, total, lines)
    RecoupMoney.showNotification(data)
    if g_server ~= nil and g_server.broadcastEvent ~= nil then
        g_server:broadcastEvent(RecoupMoneyNotificationEvent.new(data))
    end
end

-- ---------------------------------------------------------------------------------------------
-- Notification
-- ---------------------------------------------------------------------------------------------

-- What the sale notification says, as data, so every game can show it in its own language:
-- {farmId, name, total, items = {{fillTypeIndex, fillLevel}, ...} (the first lines), more = number of the others}
function RecoupMoney.getNotificationData(farmId, name, total, lines)
    local data = {farmId = farmId, name = tostring(name), total = total, items = {}, more = 0}
    for i, line in ipairs(lines) do
        if i > RecoupMoney.NOTIFICATION_MAX_ITEMS then
            data.more = #lines - RecoupMoney.NOTIFICATION_MAX_ITEMS
            break
        end
        table.insert(data.items, {fillTypeIndex = line.fillTypeIndex, fillLevel = line.fillLevel})
    end
    return data
end

function RecoupMoney.getNotificationText(data)
    local items = {}
    for _, item in ipairs(data.items) do
        table.insert(items, string.format("%s %s l", RecoupMoney.getFillTypeTitle(item.fillTypeIndex),
            RecoupMoney.formatNumber(item.fillLevel)))
    end
    if data.more > 0 then
        table.insert(items, string.format(g_i18n:getText("recoupMoney_more"), data.more))
    end
    return string.format(g_i18n:getText("recoupMoney_notification"), data.name,
        g_i18n:formatMoney(data.total, 0, true, true), table.concat(items, ", "))
end

-- Shows the notification on this game when its player belongs to the owner farm
function RecoupMoney.showNotification(data)
    if g_currentMission == nil or g_currentMission:getFarmId() ~= data.farmId
        or g_currentMission.addIngameNotification == nil then
        return
    end
    g_currentMission:addIngameNotification(FSBaseMission.INGAME_NOTIFICATION_OK, RecoupMoney.getNotificationText(data))
end

-- Server -> every client: "the contents of this building were sold"; a client of the owner farm shows it
RecoupMoneyNotificationEvent = {}
local RecoupMoneyNotificationEvent_mt = Class(RecoupMoneyNotificationEvent, Event)

InitEventClass(RecoupMoneyNotificationEvent, "RecoupMoneyNotificationEvent")

local INT32_MAX = 2147483647

-- whole number in the Int32 range
local function toInt32(value)
    return math.max(-INT32_MAX, math.min(math.floor((value or 0) + 0.5), INT32_MAX))
end

function RecoupMoneyNotificationEvent.emptyNew()
    return Event.new(RecoupMoneyNotificationEvent_mt)
end

function RecoupMoneyNotificationEvent.new(data)
    local self = RecoupMoneyNotificationEvent.emptyNew()
    self.data = data
    return self
end

function RecoupMoneyNotificationEvent:writeStream(streamId, connection)
    local data = self.data
    streamWriteUInt8(streamId, math.max(0, math.min(data.farmId, 255)))
    streamWriteString(streamId, data.name)
    streamWriteInt32(streamId, toInt32(data.total))
    streamWriteUInt8(streamId, #data.items)
    for _, item in ipairs(data.items) do
        streamWriteUInt16(streamId, math.max(0, math.min(item.fillTypeIndex, 65535)))
        streamWriteInt32(streamId, toInt32(item.fillLevel))
    end
    streamWriteInt32(streamId, toInt32(data.more))
end

function RecoupMoneyNotificationEvent:readStream(streamId, connection)
    local data = {items = {}}
    data.farmId = streamReadUInt8(streamId)
    data.name = streamReadString(streamId)
    data.total = streamReadInt32(streamId)
    local count = streamReadUInt8(streamId)
    for i = 1, count do
        local fillTypeIndex = streamReadUInt16(streamId)
        local fillLevel = streamReadInt32(streamId)
        data.items[i] = {fillTypeIndex = fillTypeIndex, fillLevel = fillLevel}
    end
    data.more = streamReadInt32(streamId)
    self.data = data
    self:run(connection)
end

function RecoupMoneyNotificationEvent:run(connection)
    -- only the server sends it; one a client sent is ignored
    if connection ~= nil and not connection:getIsServer() then
        return
    end
    RecoupMoney.showNotification(self.data)
end

function RecoupMoney.onPlaceableSell(placeable)
    RecoupMoney.payOut(placeable)
end

Placeable.onSell = Utils.prependedFunction(Placeable.onSell, RecoupMoney.onPlaceableSell)

-- ---------------------------------------------------------------------------------------------
-- Console
-- ---------------------------------------------------------------------------------------------

-- Every placeable of the farm holding goods, and what selling it would pay
function RecoupMoney:consoleList(farmIdText)
    local farmId = tonumber(farmIdText) or g_currentMission:getFarmId()
    local placeableSystem = g_currentMission.placeableSystem
    if placeableSystem == nil then
        return "No placeables"
    end

    local count, grandTotal = 0, 0
    print(string.format("RecoupMoney - farm %d", farmId))
    for _, placeable in ipairs(placeableSystem.placeables) do
        if placeable:getOwnerFarmId() == farmId then
            local total, lines = RecoupMoney.getContentsValue(placeable)
            if #lines > 0 then
                count = count + 1
                grandTotal = grandTotal + total
                print(string.format("%s: %s", placeable:getName() or "?", g_i18n:formatMoney(total, 0, true, true)))
                for _, line in ipairs(lines) do
                    print("  " .. RecoupMoney.formatLine(line))
                end
            end
        end
    end
    return string.format("%d placeable(s) holding goods worth %s in total", count, g_i18n:formatMoney(grandTotal, 0, true, true))
end

function RecoupMoney:loadMap(name)
    addConsoleCommand("rmList", "Recoup Money: what selling each placeable's contents would pay", "consoleList", RecoupMoney, "[farmId]")
end

function RecoupMoney:deleteMap()
    removeConsoleCommand("rmList")
end

addModEventListener(RecoupMoney)
