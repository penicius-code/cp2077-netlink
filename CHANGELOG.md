# Changelog

Versions 1.0.0 to 1.6.1 were built and used on game version 2.31; 1.7.0 and later are for 2.5. Shelved versions never replaced the installed one. Where only a range of dates is known, the range is given.

## 1.7.5 - 2026-11-30
### Added
- Other redscript mods can open the NetLink: `netlink_api.reds` (module `CyberslopNetLink`) adds two empty methods to the player, `CyberslopNetLinkOpen()` (does nothing while the screen is open or busy) and `CyberslopNetLinkToggle()` (same as the hotkey). The CET script observes them, notes the request and serves it on the next frame with the same refusals as the hotkey. A request pending across a load is dropped. Made for a Services row in another author's phone mod, which is a separate optional add-on and not part of this repository.

Mock 96 of 96 (8 new checks for the request path). Not run in game yet.

## 1.7.4 - 2026-11-29
### Added
- Brightness slider in the window (+0.0 to +6.0 EV in 0.5 steps, default +2.0; +1 EV is twice the light). Text and icons were hard to read in bright rooms because the screen material's light output is fixed while the game's exposure follows the scene. The archive holds 13 copies of the screen entity and mesh that differ only in that value; the slider picks which one is spawned. Changing it with the screen open reopens it.
- Each brighter copy lowers the ray tracing bias by its boost, so the panel should not light the room more than before with ray or path tracing.

Mock 88 of 88; all 13 entities round-tripped; the base copy is byte-identical to 1.7.2. Not run in game yet.

## 1.7.3 - 2026-11-29
### Fixed
- The browser home page was drawn twice: scrolling showed a second set of icons and labels under the first. The page was requested twice before the first spawn had called back, and the older widget stayed in the container. New `netlink_browser.reds` removes leftovers when a page has spawned (applies to every in-game computer).
### Added
- "Keep my FOV", on by default: the device camera always uses the player's current field of view. Before, the 1.6.0 clamp narrowed it, so at FOV 100 the screen looked like FOV 90. Where the panel would have to sit inside the near plane it now covers less of the view instead. Off gives the 1.6.0 behaviour.

Used in game.

## 1.7.2 - 2026-11-29
### Changed
- The screen entity is built from the game's own files only: the computer device and its logic from `bunker_laptop.ent`, the screen, UI and zoom camera from `computer_appearance_3.ent`. Up to 1.7.1 it was an edited copy of an entity from Computer Anywhere. The settings NetLink changes are set by `tools/build_ent.py`; the hand-held tablet parts that were never used are left out. Behaviour unchanged.

Used in game.

## 1.7.1 - 2026-11-23
### Fixed
- Second fix for driving and autodrive after 1.7.0 failed its in-game test. The device is bound to the player's body root with "keep world transform" on, as the game does, so it rides with the player and the car inside the engine.
- The device camera is lined up against the player's rendered view: measured before the zoom, measured again after it, and the difference taken out through local transforms. The gap between the placed and the rendered pose while driving is learned and stored in `config.json`.
- Getting in or out of a vehicle, or switching the vehicle camera, closes the screen.
- If the binding does not hold, the device falls back to the per-frame follow of 1.6.1, with the same line-up.

In use in the author's game and working; tested.

## 1.7.0 - 2026-11-23
### Changed
- First engine binding for driving and autodrive (to a camera component, "keep world transform" off). Refuses during the autodrive cinematic camera.

Failed its in-game test: in a car the view came from the footwell or from behind the seat. See the engineering notes in the README.

## 1.6.1 - 2026-11-07
### Fixed
- Unticking "Darken screen" in the window works again.
- A hit on the player while the screen is open no longer deletes the device during the camera blend-out.
- "Reload all mods" while the screen is open releases the camera first; the new instance deletes the old device afterwards.
- Spawning times out even when the entity exists. Opening is refused while controlling a security camera or turret.
- Minimum screen distance 0.115 m, so on foot the screen is placed exactly as in 1.3.0.

## 1.6.0 - 2026-11-07
### Fixed
- Works in vehicles: the screen is never closer than the device camera's near plane; where it would need to be, the device camera's field of view is narrowed instead. Built on 1.3.0.

Used in vehicles; a fault remained while driving.

## 1.4.0 and 1.5.0 - 2026-11-04
- 1.4.0 preloaded the device's resources; it changed nothing in game. 1.5.0 kept one device alive between opens. Both were reverted; 1.6.0 is built on 1.3.0.

## 1.3.0 - 2026-11-04
### Added
- Screen dimmer: a toggle and a darkness slider that put one dark grading layer over the whole picture through DigitalVixen Core. Optional hotkey.

Installed and used in game. 1.3.1 and 1.3.2 (keeping the screen bright under the dimmer) both failed in game and were shelved.

## 1.2.0 - 2026-11-03 to 2026-11-04
- A background opacity slider. It changed nothing in game; shelved.

## 1.1.0 - 2026-11-03
### Added
- Opacity slider (see-through screen material) and a panel width slider up to the full view.
### Fixed
- "Unstick" no longer deletes a device whose camera is active (that crashed the game in 1.0.0).

Confirmed working in game.

## 1.0.0 - 2026-11-03
- First version: a computer screen in the optics on one key, following the player.

First in-game test: worked, except that "Unstick" crashed the game.
