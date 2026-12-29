# AZ Aimbot

Roblox client-side aim and ESP script using the [Obsidian UI library](https://github.com/deividcomsono/Obsidian). `AZ` contains the implementation; `Aimbot` is a loader for the **main branch** version, not the local working copy. Branch changes are not visible through that loader until published to main or the loader URL is changed.

## Aim and targeting

Enable Instant or Legit Aimlock in the Aimlock tab. E toggles instant aim by default; change it with the key picker. Hold-to-aim instead requires holding that key while an aim mode is enabled. Q / controller B skips the current target until it leaves the valid target area. The whitelist always protects selected players, independently of team check.

In addition to FOV, wall check, team check, range, smoothing and velocity prediction, the aim tab includes:

- R6/R15 torso targeting and closest visible-on-screen body-part selection (the wall check still applies to the selected part).
- Screen, nearest-player and lowest-health priorities; optional sticky targeting.
- Force-field and airborne filters, minimum health percentage, vertical aim offset and pixel deadzone.
- Optional target marker and target-name overlay.
- Trigger-only-while-aiming mode and independent trigger range. The trigger uses a center-screen ray, not merely any target in the FOV.

Prediction is a simple velocity lead in seconds; it does not model projectile physics. A custom character without standard parts may not be targetable.

## Interface, visuals and team

Startup displays an animated, Itachi-inspired AZ overlay (procedurally drawn Sharingan eye with a black iris rim and comma tomoe, cascading title with a shimmer sweep, falling crimson droplets, a faint red glyph-rain backdrop and real initialization stages; chunks are downloaded in parallel to shorten startup). If loading fails, the overlay shows a readable error message, reports it in the console and closes cleanly. The window snaps to screen edges/center while dragging and shows a sidebar tab indicator; an optional always-on-top mode, corner notification sides and the ColorPicker animation are available. The default Obsidian theme uses a dark/cyan HUD style; an existing saved theme can override it. The FOV includes optional HUD ticks and the active target has an optional screen-space reticle.

Enable **ESP → HUD elements → Enable HUD** for boxes, names, vertical health bars and distance; each component has its own switch. The HUD offers outlined corner/full frames, character-bound projection, health percentage, target accent, distance, display names, team colors and range. Tracers, highlights and hitbox preview have independent switches. ESP uses studs for distance. The **hitbox preview** is a scaled, local visual of the target's root part, not a hitbox expander: it does not change collisions, weapon behavior or server-side hit detection.

The Team tab has a protected-player roster, a separate nearby selection area and one marker toggle. The nearby radius uses horizontal distance; protected players are excluded from aim, trigger and ESP regardless of team-check state. The roster is session-only and is deliberately excluded from saved configs. The circular indicators are translucent local discs, not server hitboxes.

The Performance tab has an FPS boost that locally disables particle emitters, trails, beams, smoke, fire, sparkles and post-processing effects, including new effects while enabled. It restores saved enabled states on disable/unload; FPS gains depend on the game. Fullbright, an FPS counter, crosshair and custom camera FOV are separate options. Performance and lighting settings can affect the intended appearance of a game; changes made by the game itself during an override may be replaced by the saved values on restoration.

Movement settings, sky presets, themes and config saving remain available. Insert toggles the window by default; change the menu key in UI Settings. UI Settings also provides interface scale, notification side and an optional draggable AZ label. Use **UI Settings → Unload AZ AIMBOT** to disconnect loops and remove drawings, rings and highlights; it also restores changed movement, lighting, effects and camera FOV. Re-running replaces the previous instance.

## Compatibility and testing

Requires a Roblox client environment supporting `loadstring`, HTTP requests and the executor-specific `Drawing` API; the trigger bot also requires working `VirtualInputManager` mouse events. Obsidian and its add-ons are loaded remotely, so availability and upstream changes affect startup. The script targets players with a standard `Humanoid` and body parts. Custom characters, teams, cameras, input systems, weapons, mobile controls, or server-authoritative movement and hit detection may not work. Using third-party scripts may violate a game's or platform's rules.

Run focused mocked Lua logic tests with `python -m pip install lupa` and `python -m unittest discover -s tests -v`. These cover target eligibility, ESP bounds and vertical health layout, roster synchronization, loader cancellation and FPS-boost state restoration; they are not Roblox integration tests. There is no Roblox runtime in this repository. Validate in a permitted test environment, including respawns, team changes, R6/R15/custom characters, wall checks, trigger input, reload/unload, performance and executor compatibility.
