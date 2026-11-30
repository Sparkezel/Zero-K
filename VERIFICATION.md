# RmlUi port verification checklist

Per-PR in-game verification items. Every port is disabled by default
(`enabled = false`); enable per-widget with `luaui enablewidget <name>`.
Requires Recoil >= 2026.06 (RmlUi in LuaUI).

---

## PR #25 — RmlUi chat console (gui_rmlui_chat)

Risks:
- Dedupe counter is now a separate color segment (raw chili `\255` bytes dropped) — mark color may differ from chili.
- Player colors resolve at message time; lobby-phase players fall back to `#o` grey.
- Initial console buffer replay is pcall-wrapped — if cawidgets hasn't injected ProcessConsoleBuffer yet, the buffer silently doesn't replay.

Checks:
1. Ally / enemy / spec chat colors match chili version
2. Identical message spam increments the dedupe counter in place
3. Highlight filters (highlight_filter_allies/enemies/specs/other) gate correctly
4. Autohide timer hides/shows the console
5. WG.chat.showConsole / hideConsole contract works from other widgets

## PR #26 — Pro Console2 (gui_rmlui_proconsole2)

Risks:
- Stream split (chat vs console) depends on MessageIsChatInfo parity — 'other' messages with hideLog=true go to the console stream only.
- Fade is data-bound opacity (life countdown) rather than per-control font fades — visual timing may differ slightly.
- Name column width is fixed (120dp) — long player names truncate.

Checks:
1. Chat messages appear in BOTH chat and backchat streams
2. Log spam ('other' type) appears only in the console stream
3. Dedupe prefix shows on repeated messages in both streams
4. Backlog toggle shows/hides the persistent panel
5. Sounds play: ally msg → talk.wav, label → label sound, highlight → cash-register

## PR #26 (stacked) — keyboard menu grid (gui_rmlui_keyboardmenu)

Risks:
- Only the grid + tab display is ported; the radial build menu navigation is deferred.
- Key labels come from keys_display config — custom local keybind overrides are not reflected.
- D-key radial build menu action is registered but the radial menu itself is deferred.

Checks:
1. Keys highlight when the matching modifier tab is active
2. Tab clicks (none/ctrl/alt/meta/unbound) reassign commands
3. Clicking an assigned key dispatches the command

## PR #26 (stacked) — deluxe player list (gui_rmlui_deluxeplayerlist)

Risks:
- Simplified columns: name / status / ping / cpu only.
- Deferred: clan/country/rank columns, win counters, share buttons, tooltips.

Checks:
1. Rows appear per player with team colors
2. Status markers (? for inactive, spec for spectators) display
3. Ping/cpu values update each second

## PR #26 (stacked) — share panel (gui_rmlui_share)

Risks:
- Quick share buttons issue Spring.ShareResources directly — no confirmation.
- Share amount is fixed by the shareAmount option (default 100).

Checks:
1. Rows show current metal/energy storage per player
2. +M / +E buttons transfer the option-configured amount
3. Team IDs resolve correctly (share goes to the right team)

## PR #26 (stacked) — core selector (gui_rmlui_core_selector)

Risks:
- Category tracking (comms/facs/cons/bombers) is event-driven — units owned at Initialize are picked up, but transports carrying cons are not (deferred).
- No health bars yet.

Checks:
1. Buttons appear for owned commanders/factories/idle cons/bombers
2. Click selects the unit
3. Destroyed units drop off the list

## PR #26 (stacked) — context menu stats window (gui_rmlui_contextmenu)

Risks:
- Simplified: shows only name/health/cost/mass/speed — weapon tables, abilities, commander modules deferred.
- Feature traces (right-click on features) fall back to the feature def name.

Checks:
1. Meta+click on a unit shows the stats window at the cursor
2. Click elsewhere hides it
3. Feature right-clicks show the feature def name

## PR #26 (stacked) — galaxy battle handler (gui_rmlui_galaxy_battle_handler)

Risks:
- Campaign-only — no-op outside singleplayercampaignbattleid modoption.
- Sends Campaign_PlanetBattleWon / Lost to the lua menu — check the menu handler receives it.

Checks:
1. Victory sustain frame (50) delays the result correctly
2. Won/lost class toggles the result window color
3. Mission result sends exactly once

## PR #26 (stacked) — docking API + demo

Risks:
- WG.crude.OpenPath / ShowMenu service API — check the epicmenu opens the right settings path.
- Docking demo drag behavior may differ from chili tweakDraggable.

## PR #26 (stacked) — epicmenu shell

Deferred: keybind capture UI, search, widget list, main-panel button grid, exit-confirm window, i18n, skins.
Check that the shell opens and the options registry lists bool/number/list/button entries.

## PR #26 (stacked) — endgame window

Deferred: full line-graph stats rendering (blocked on canvas/polyline in Recoil's RmlUi bindings) — grouped bar chart renders instead.
Check: Awards/Statistics/APM tabs populate, exit-to-lobby works.

## PR #26 (stacked) — spectator panels

Deferred: flash animation, win counters.
Check: per-side income/storage summaries update each second.
