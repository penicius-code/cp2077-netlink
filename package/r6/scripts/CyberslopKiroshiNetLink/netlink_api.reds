// Cyberslop Kiroshi NetLink 1.7.5 - open request for other mods (2026-11-30)
// Two empty methods on the player (not final, same shape as the Custom Quickslots bridge). The CET mod (init.lua) observes them and opens / toggles the NetLink
// on the next frame, with the same refusals as its hotkey (cinematic scene, braindance, dead, another device).
//
// From any redscript mod:
//   GetPlayer(game).CyberslopNetLinkOpen();     opens it; nothing happens when it is open already
//   GetPlayer(game).CyberslopNetLinkToggle();   same as the hotkey
// Guard the caller with @if(ModuleExists("CyberslopNetLink")) so it compiles without NetLink.
// Used by the optional Smartphone Services row add-on.

module CyberslopNetLink

@addMethod(PlayerPuppet)
public func CyberslopNetLinkOpen() -> Void {}

@addMethod(PlayerPuppet)
public func CyberslopNetLinkToggle() -> Void {}
