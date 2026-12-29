"""Mocked tests for the AZ boot overlay (loading screen).

Run: python -m pip install lupa && python -m unittest discover -s tests
These tests emulate enough of the Roblox UI/Instance API to create the overlay,
drive its stages and close it. They are not Roblox integration tests: fonts,
enum values, layout and rendering are not validated.
"""
from pathlib import Path
import unittest

try:
    from lupa import LuaRuntime
except ImportError:
    LuaRuntime = None

SOURCE = (Path(__file__).resolve().parents[1] / 'AZ').read_text()
BOOT_SRC = SOURCE.split('local function StartAZ()', 1)[0]

PRELUDE = """
registry, renderConns = {}, {}
warn = function(msg) end
local MockInstance = {}
MockInstance.__index = MockInstance
function MockInstance:Destroy() self.destroyed = true end
Instance = { new = function(kind)
    local self = setmetatable({ kind = kind, destroyed = false }, MockInstance)
    table.insert(registry, self)
    return self
end }
function gethui() return {} end
local playersService = { LocalPlayer = { WaitForChild = function(self, _) return {} end } }
local textService = {}
function textService.GetTextSize(self, text, size, font, bounds)
    return { X = #text * size * 0.62, Y = size }
end
local spawnedTasks = {}
task = {
    spawn = function(fn) table.insert(spawnedTasks, fn) end,
    delay = function(_, fn) table.insert(spawnedTasks, fn) end,
    wait = function(_) return 0 end,
}
local runService = {}
runService.RenderStepped = {}
function runService.RenderStepped.Connect(self, cb)
    local conn = { callback = cb, connected = true }
    conn.Disconnect = function(c) c.connected = false end
    table.insert(renderConns, conn)
    return conn
end
local tweenService = {}
function tweenService.Create(self, target, info, goals)
    return { Play = function() for k, v in pairs(goals) do target[k] = v end end }
end
local coreGui = {}
game = {}
function game:GetService(name)
    if name == "RunService" then return runService
    elseif name == "TweenService" then return tweenService
    elseif name == "CoreGui" then return coreGui
    elseif name == "Players" then return playersService
    elseif name == "TextService" then return textService end
    return {}
end
Enum = setmetatable({}, { __index = function(_, ns)
    return setmetatable({}, { __index = function(_, k) return ns .. "." .. k end })
end })
Color3 = {
    fromRGB = function(r, g, b) return { r = r, g = g, b = b } end,
    new = function(...) return {} end,
}
ColorSequenceKeypoint = { new = function(t, c) return { time = t, color = c } end }
NumberSequenceKeypoint = { new = function(t, v) return { time = t, value = v } end }
ColorSequence = { new = function(a, b) if type(a) == "table" and b == nil then return a end return { a = a, b = b } end }
NumberSequence = { new = function(a, b) if type(a) == "table" and b == nil then return a end return { a = a, b = b } end }
TweenInfo = { new = function(...) return {} end }
UDim = { new = function(s, o) return { Scale = s, Offset = o } end }
UDim2 = {
    new = function(sx, ox, sy, oy) return { kind = "scale", X = sx, XO = ox, Y = sy, YO = oy } end,
    fromScale = function(x, y) return { kind = "fromScale", X = x, Y = y } end,
    fromOffset = function(x, y) return { kind = "fromOffset", X = x, Y = y } end,
}
Vector2 = { new = function(x, y) return { X = x, Y = y } end }
"""

RETURN_HANDLES = "\nreturn boot, registry, renderConns\n"


def lua_values(table):
    try:
        return list(table.values())
    except AttributeError:
        return list(table)


def find_all(items, kind):
    return [i for i in lua_values(items) if i.kind == kind]


def find_one(items, predicate):
    for item in items:
        if predicate(item):
            return item
    return None


@unittest.skipUnless(LuaRuntime, 'lupa is required for Lua logic tests')
class BootOverlayTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(PRELUDE)

    def rebuild(self):
        return self.lua.execute(BOOT_SRC + RETURN_HANDLES)

    def test_stage_updates_status_percent_and_fill(self):
        boot, registry, render_conns = self.rebuild()
        boot.Stage("Building interface", 0.58)
        for _ in range(60):  # let the percentage sweep catch up to the stage target
            render_conns[1].callback()
        labels = find_all(registry, "TextLabel")
        status = find_one(labels, lambda l: l.Text == "BUILDING INTERFACE")
        percent = find_one(labels, lambda l: l.Text == "58%")
        self.assertIsNotNone(status, "status label should show the upper-cased stage")
        self.assertIsNotNone(percent, "percent label should show the stage progress")
        fill = find_one(find_all(registry, "Frame"),
                        lambda f: getattr(f, "Size", None) is not None and f.Size.kind == "fromScale" and abs(f.Size.X - 0.58) < 1e-9)
        self.assertIsNotNone(fill, "progress fill should tween to the stage progress")
        boot.Stage("Over limit", 7)
        for _ in range(80):
            render_conns[1].callback()
        self.assertIn("100%", [l.Text for l in find_all(registry, "TextLabel")])
        boot.Close()

    def test_failed_stage_shows_readable_error_and_close_is_clean(self):
        boot, registry, render_conns = self.rebuild()
        boot.Stage("HTTP 403: interface download refused", 1, True)
        labels = find_all(registry, "TextLabel")
        status = find_one(labels, lambda l: l.Text == "STARTUP FAILED")
        detail = find_one(labels, lambda l: l.Text == "HTTP 403: interface download refused")
        self.assertIsNotNone(status)
        self.assertIsNotNone(detail)
        self.assertTrue(detail.Visible)
        boot.Close()
        boot.Close()  # double close must be a no-op
        guis = find_all(registry, "ScreenGui")
        self.assertEqual(len(guis), 1)
        self.assertTrue(guis[0].destroyed)
        self.assertFalse(render_conns[1].connected, "render loop must be disconnected on close")
        self.assertIsNone(self.lua.globals()._G.AZLoadingClose)

    def test_rerun_cancels_previous_overlay_without_duplicates(self):
        first, registry, render_conns = self.rebuild()
        first.Stage("Loading visual modules", 0.25)
        # drive one animation frame; must not error and must rotate the rotor
        render_conns[1].callback()
        second, registry2, _ = self.rebuild()
        self.assertTrue(first.Cancelled())
        guis = find_all(registry, "ScreenGui")
        self.assertEqual(len(guis), 2)
        self.assertTrue(all(g.destroyed for g in guis[:1]), "stale overlay must be destroyed on re-run")
        self.assertFalse(guis[1].destroyed)
        self.assertFalse(render_conns[1].connected, "stale animation must be disconnected on re-run")
        # a cancelled overlay must refuse to advance stages
        self.lua.globals().staleBoot = first
        self.lua.execute("staleRaised = pcall(function() staleBoot.Stage('x', 0.5) end)")
        self.assertFalse(self.lua.globals().staleRaised)
        second.Stage("Systems ready", 1)
        second.Close()
        self.assertIsNone(self.lua.globals()._G.AZLoadingClose)

    def test_sharingan_matrix_and_title_cascade_created(self):
        boot, registry, render_conns = self.rebuild()
        labels = find_all(registry, "TextLabel")
        letters = [l for l in labels if l.Font == "Font.Garamond" and l.TextSize == 30]
        self.assertEqual(len(letters), 8, "AZ AIMBOT cascade should create one label per non-space letter")
        matrix = [l for l in labels if l.Font == "Font.Code"]
        self.assertEqual(len(matrix), 26 * 7, "matrix rain should fill 26 columns of 7 glyphs")
        rotor = find_one(find_all(registry, "Frame"), lambda f: getattr(f, "Rotation", None) is not None)
        self.assertIsNotNone(rotor)
        boot.Close()

    def test_render_callback_and_droplets_do_not_error_over_time(self):
        boot, registry, render_conns = self.rebuild()
        callback = render_conns[1].callback
        for _ in range(240):  # ~4 simulated seconds of frames
            callback()
        rotor = find_one(find_all(registry, "Frame"), lambda f: getattr(f, "Rotation", None) is not None)
        self.assertIsNotNone(rotor)
        self.assertGreaterEqual(rotor.Rotation, 0)
        self.assertLess(rotor.Rotation, 360)
        boot.Close()
        callback()  # stale callback after close must not corrupt anything


if __name__ == '__main__':
    unittest.main()
