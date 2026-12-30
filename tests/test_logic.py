"""Focused tests for pure target filtering and reversible FPS boost logic.

Run: python -m pip install lupa && python -m unittest discover -s tests
These mocks do not replace Roblox/executor integration tests.
"""
from pathlib import Path
import unittest

try:
    from lupa import LuaRuntime
except ImportError:
    LuaRuntime = None

SOURCE = (Path(__file__).resolve().parents[1] / 'AZ').read_text()


@unittest.skipUnless(LuaRuntime, 'lupa is required for Lua logic tests')
class LogicTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)

    def test_boot_fallback_and_concurrent_cancel(self):
        self.lua.execute("""
            warn=function(...) end
            game={}; function game:GetService(_) return {} end
            task={wait=function(_) return end}
            os={clock=function() return 0 end}
            Instance={new=function(_) error("no GUI access") end}
        """)
        loader = SOURCE.split('local function StartAZ()', 1)[0]
        first = self.lua.execute(loader + '\nreturn boot')
        self.assertFalse(first.Cancelled())
        first.Stage('loading', 0.25, False)
        second = self.lua.execute(loader + '\nreturn boot')
        self.assertTrue(first.Cancelled())
        first.Close()  # The older run must not clear the newer cancellation hook.
        self.assertIsNotNone(self.lua.globals()._G.AZLoadingClose)
        self.assertFalse(second.Cancelled())
        second.Close()
        self.assertIsNone(self.lua.globals()._G.AZLoadingClose)

    def test_target_eligibility(self):
        self.lua.execute('''
            Camera = {}; Players = {}; LocalPlayer = {}; Enum = {Material={Air="Air",Ground="Ground"}}
            minHealthPercent = 0; ignoreForceFields = false; ignoreAirborne = false
            enemy = true; function IsEnemy(_) return enemy end
            hum = {Health=50, MaxHealth=100, FloorMaterial="Ground"}
            char = {force=false}
            function char:FindFirstChildOfClass(name)
                if name == "Humanoid" then return hum end
                if name == "ForceField" and self.force then return {} end
            end
            player = {Parent=Players, Character=char}
        ''')
        code = SOURCE.split('local function IsPlayerEligible(player)', 1)[1].split('\nIsTargetValid = function', 1)[0]
        self.lua.execute('function IsPlayerEligible(player)' + code)
        eligible = self.lua.globals().IsPlayerEligible
        g = self.lua.globals()
        self.assertTrue(eligible(g.player))
        g.hum.Health = 0
        self.assertFalse(eligible(g.player))
        g.hum.Health = 50
        g.minHealthPercent = 51
        self.assertFalse(eligible(g.player))
        g.minHealthPercent = 50
        self.assertTrue(eligible(g.player))
        g.ignoreForceFields, g.char.force = True, True
        self.assertFalse(eligible(g.player))
        g.char.force = False
        g.ignoreAirborne, g.hum.FloorMaterial = True, 'Air'
        self.assertFalse(eligible(g.player))
        g.ignoreAirborne, g.enemy = False, False
        self.assertFalse(eligible(g.player))
        g.enemy, g.player.Parent = True, None
        self.assertFalse(eligible(g.player))

    def test_esp_health_is_vertical_and_hides_when_disabled(self):
        self.lua.execute("""
            math.clamp = function(n, lo, hi) return math.max(lo, math.min(hi, n)) end
            Vector2 = {new=function(x,y) return {X=x,Y=y} end}
            Color3 = {new=function(...) return {Lerp=function(self, _, _) return self end} end,
                      fromRGB=function(...) return {Lerp=function(self, _, _) return self end} end}
            local vector = {}; vector.__sub = function() return {Magnitude=10} end
            local position = setmetatable({}, vector)
            Camera={CFrame={Position=position}, ViewportSize={X=800,Y=600}}
            root={Position=position, Size=1}; function root:IsA(name) return name == "BasePart" end
            hum={Health=40, MaxHealth=100}
            char={}; function char:FindFirstChild(name) return root end
            function char:FindFirstChildOfClass(name) return hum end
            player={Character=char,Name="Target",DisplayName="Target",TeamColor={Color={}}}
            LocalPlayer={}; Players={}; function Players:GetPlayers() return {player} end
            function IsEnemy(_) return true end
            ESPObjects={}; bootComplete=true; HealthESPEnabled=true; BoxESPEnabled=false
            Enum={Font={GothamBold="Font.GothamBold"}}
            TracersEnabled=false; ChamsEnabled=false; hitboxVisible=false; espMaxDistance=0
            espHealthText=true; showDistance=false; NameESPEnabled=false; displayNames=false
            espTeamColor=false; ESPColor={}; espHighlightTarget=false; boxThickness=1
            function GetScreenBounds(_, _) return Vector2.new(10,20), Vector2.new(40,100) end
            function GetDrawing(object, name, kind)
                object.drawings[name] = object.drawings[name] or {}
                return object.drawings[name]
            end
            function DrawLine(...) end
        """)
        code = SOURCE.split('local function UpdateESP()', 1)[1].split('\nConnect(RunService.RenderStepped, UpdateESP)', 1)[0]
        self.lua.execute('function UpdateESP()' + code)
        g = self.lua.globals()
        g.UpdateESP()
        drawings = g.ESPObjects[g.player].drawings
        self.assertTrue(drawings.healthBar.Visible)
        self.assertEqual(drawings.healthBar.Size.X, 3)
        self.assertEqual(drawings.healthBar.Size.Y, 40)
        self.assertEqual(drawings.healthBar.Position.Y, 80)
        self.assertEqual(drawings.healthText.Text, '40%')
        g.hum.MaxHealth = 0
        g.UpdateESP()
        self.assertFalse(drawings.healthBar.Visible)
        self.assertEqual(drawings.healthText.Text, '0%')
        g.HealthESPEnabled = False
        g.UpdateESP()
        self.assertFalse(drawings.healthBackground.Visible)
        self.assertFalse(drawings.healthText.Visible)

    def test_projected_bounds_and_near_plane_fallback(self):
        self.lua.execute("""
            math.clamp=function(n,lo,hi) return math.max(lo,math.min(hi,n)) end
            Vector2={new=function(x,y) return {X=x,Y=y} end}
            Vector3={new=function(x,y,z) return {X=x,Y=y,Z=z} end}
            Camera={ViewportSize={X=800,Y=600},FieldOfView=70}
            function Camera:WorldToViewportPoint(p)
                return {X=400+p.X*10,Y=300+p.Y*10,Z=10}, true
            end
            root={Position={X=0,Y=0,Z=10}}
            cf={}; function cf:PointToWorldSpace(point) return point end
            character={}; function character:GetBoundingBox() return cf, {X=4,Y=6,Z=2} end
            os={clock=function() return 100 end}
        """)
        code = SOURCE.split('local function GetScreenBounds(character, root, object)', 1)[1].split('\nlocal function DrawLine', 1)[0]
        self.lua.execute('function GetScreenBounds(character, root, object)' + code)
        g = self.lua.globals()
        origin, size = g.GetScreenBounds(g.character, g.root)
        self.assertEqual((origin.X, origin.Y, size.X, size.Y), (380, 270, 40, 60))
        self.lua.execute('function character:GetBoundingBox() error("no bounds") end')
        origin, size = g.GetScreenBounds(g.character, g.root)
        self.assertGreater(size.X, 0)
        self.assertGreater(size.Y, size.X)
        self.assertAlmostEqual(origin.X + size.X / 2, 400)

    def test_roster_refresh_does_not_overwrite_selection(self):
        self.lua.execute("""
            Players={}; LocalPlayer={};
            a={Name="A",DisplayName="Alpha",Parent=Players}
            b={Name="B",DisplayName="Bravo",Parent=Players}
            function Players:GetPlayers() return {LocalPlayer,a,b} end
            _G.TeamList={a,b};
            WhitelistDropdown={}
            function WhitelistDropdown:SetValues(values)
                self.values=values
                if syncingWhitelist then ignored=ignored+1 else _G.TeamList={} end
            end
            function WhitelistDropdown:SetValue(values)
                self.value=values
                if syncingWhitelist then ignored=ignored+1 else _G.TeamList={} end
            end
            ignored=0; syncingWhitelist=false; teamStatusLabel=nil
        """)
        options_code = SOURCE.split('local function GetWhitelistOptions(excludedPlayer)', 1)[1].split('\nlocal function UpdateTeamStatus()', 1)[0]
        refresh_code = SOURCE.split('RefreshWhitelistDropdown = function(excludedPlayer)', 1)[1].split('\nUpdateAllRings = function()', 1)[0]
        self.lua.execute('function GetWhitelistOptions(excludedPlayer)' + options_code +
                         '\nfunction UpdateTeamStatus() end\nfunction RefreshWhitelistDropdown(excludedPlayer)' + refresh_code)
        g = self.lua.globals()
        g.RefreshWhitelistDropdown(None)
        self.assertEqual(g.ignored, 2)
        self.assertTrue(g.WhitelistDropdown.value['A/Alpha'])
        self.assertTrue(g.WhitelistDropdown.value['B/Bravo'])
        self.assertEqual(len(g._G.TeamList), 2)
        g.RefreshWhitelistDropdown(g.a)
        self.assertIsNone(g.WhitelistDropdown.value['A/Alpha'])
        self.assertTrue(g.WhitelistDropdown.value['B/Bravo'])
        self.assertEqual(len(g.WhitelistDropdown['values']), 1)

    def test_fps_boost_restores_original_values_and_new_effects(self):
        self.lua.execute('''
            function effect(kind, enabled)
                local item = {kind=kind, Enabled=enabled, Parent=true}
                function item:IsA(name) return self.kind == name end
                return item
            end
            a=effect("ParticleEmitter",true); b=effect("Trail",false); c=effect("Part",true)
            workspace={}; Lighting={}
            function workspace:GetDescendants() return {a,b,c} end
            function Lighting:GetDescendants() return {} end
        ''')
        code = SOURCE.split('local boostOriginal = {}', 1)[1].split('\nConnect(workspace.DescendantAdded', 1)[0]
        self.lua.execute('local boostOriginal = {}' + code + '\nboost = SetBoost; apply = ApplyBoost')
        g = self.lua.globals()
        g.boost(True)
        self.assertFalse(g.a.Enabled)
        self.assertFalse(g.b.Enabled)
        self.assertTrue(g.c.Enabled)
        self.lua.execute('d=effect("Beam",true); apply(d)')
        self.assertFalse(g.d.Enabled)
        g.boost(False)
        self.assertTrue(g.a.Enabled)
        self.assertFalse(g.b.Enabled)
        self.assertTrue(g.d.Enabled)
        g.boost(False)  # idempotent
        self.assertTrue(g.a.Enabled)


if __name__ == '__main__':
    unittest.main()
