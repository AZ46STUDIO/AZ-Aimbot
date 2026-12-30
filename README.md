# AZ Aimbot

Roblox client-side aim and ESP script using the [Obsidian UI library](https://github.com/deividcomsono/Obsidian). `AZ` contains the implementation; `Aimbot` is a loader for the **main branch** version, not the local working copy. Branch changes are not visible through that loader until published to main or the loader URL is changed.

## Aim and targeting

Enable the aimbot in the **Aimbot** tab. E toggles it by default; change the key with the aim-key picker. Hold-to-aim instead requires holding that key while the aimbot is enabled; smoothing (0 = snappy) shapes how the camera moves. Q / controller B skips the current target until it leaves the valid target area. The whitelist always protects selected players, independently of team check.

In addition to the targeting radius, line-of-sight check, team check, range and velocity prediction, the Aimbot tab includes:

- R6/R15 torso targeting and closest visible-on-screen body-part selection (the wall check still applies to the selected part).
- Screen, nearest-player and lowest-health priorities; optional sticky targeting.
- Force-field and airborne filters, minimum health percentage, vertical aim offset and pixel deadzone.
- Optional target marker and target-name overlay.
- A dedicated Triggerbot box: enable it, then choose R2 (controller shoot button) or a custom PC/mouse keybind (changeable anytime via the key picker). It fires AZ's simulated shot whenever your crosshair is on a valid target, with an adjustable fire delay and an optional only-while-aiming mode. It uses a center-screen ray, not merely any target in the FOV.

Prediction is a simple velocity lead in seconds; it does not model projectile physics. A custom character without standard parts may not be targetable.

## Interface, visuals and team

Startup displays an animated, Itachi-inspired AZ overlay (procedurally drawn Sharingan eye with a black iris rim and comma tomoe, cascading title with a shimmer sweep, falling crimson droplets, a dense red glyph-rain backdrop and real initialization stages paced to stay legible; chunks are downloaded in parallel to shorten startup). `AZ-LoadingPreview` is a non-ending loader for evaluating the overlay; press P to dismiss it. If loading fails, the overlay shows a readable error message, reports it in the console and closes cleanly. Scene overlays (FOV circle, ESP drawings, crosshair) stay hidden until the loading screen has finished. The window snaps to screen edges/center while dragging and shows a sidebar tab indicator; an optional always-on-top mode, corner notification sides and the ColorPicker animation are available. The default Obsidian theme uses a dark/cyan HUD style; an existing saved theme can override it. The FOV includes optional HUD ticks and the active target has an optional screen-space reticle.

Each ESP component has its own switch: boxes, names, vertical health bars and distance. The name text is bold, drawn on a dark chip for readability against any background, and clamped to the screen edges; **use usernames** switches from display names to raw usernames. The HUD offers outlined corner/full frames, character-bound projection, health percentage, target accent, distance, team colors and range. Tracers, highlights and hitbox preview have independent switches. ESP uses studs for distance. The **hitbox preview** is a scaled, local visual of the target's root part, not a hitbox expander: it does not change collisions, weapon behavior or server-side hit detection.

The Team tab has a protected-player roster, a separate nearby selection area and one marker toggle. The nearby radius uses horizontal distance; protected players are excluded from aim, trigger and ESP regardless of team-check state. The roster is session-only and is deliberately excluded from saved configs. The circular indicators are translucent local discs, not server hitboxes.

The Misc tab now carries the performance options: an FPS boost that locally disables particle emitters, trails, beams, smoke, fire, sparkles and post-processing effects, including new effects while enabled. It restores saved enabled states on disable/unload; FPS gains depend on the game. Fullbright and an FPS counter are separate options. The Aimbot tab hosts the crosshair overlay and the camera-FOV override. Performance and lighting settings can affect the intended appearance of a game; changes made by the game itself during an override may be replaced by the saved values on restoration.

The Misc tab holds movement (speed, jump power, noclip), the sky presets (**Skys** box), the performance options, and a **Servers** box with Rejoin, Server Hop and an option to join the smallest public server. Themes and config saving remain available. Insert toggles the window by default; change the menu key in UI Settings. UI Settings also provides interface scale, notification side and an optional draggable AZ label. Use **UI Settings → Unload AZ AIMBOT** to disconnect loops and remove drawings, rings and highlights; it also restores changed movement, lighting, effects and camera FOV. Re-running replaces the previous instance.

## Compatibility and testing

Requires a Roblox client environment supporting `loadstring`, HTTP requests and the executor-specific `Drawing` API; the trigger bot also requires working `VirtualInputManager` mouse events. Obsidian and its add-ons are loaded remotely, so availability and upstream changes affect startup. The script targets players with a standard `Humanoid` and body parts. Custom characters, teams, cameras, input systems, weapons, mobile controls, or server-authoritative movement and hit detection may not work. Using third-party scripts may violate a game's or platform's rules.

Run focused mocked Lua logic tests with `python -m pip install lupa` and `python -m unittest discover -s tests -v`. These cover target eligibility, ESP bounds and vertical health layout, roster synchronization, loader cancellation and FPS-boost state restoration; they are not Roblox integration tests. There is no Roblox runtime in this repository. Validate in a permitted test environment, including respawns, team changes, R6/R15/custom characters, wall checks, trigger input, reload/unload, performance and executor compatibility.
