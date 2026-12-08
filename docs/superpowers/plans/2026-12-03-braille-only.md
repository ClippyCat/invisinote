# Braille-only Output Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A braille-only mode (NVDA+ALT+B + settings checkbox) that sends every Invisinote message to braille only, held until the next action.

**Architecture:** A stdlib-only module `_braille.py` holds the display/hold logic with the NVDA handler and region class injected (unit-testable with fakes). `__init__.py` gains `_report(text)` replacing every `ui.message`, the toggle script, persistence, and the checkbox.

**Tech Stack:** Python (NVDA add-on), wx, gettext, unittest.

**Spec:** `docs/superpowers/specs/2026-12-03-braille-only-design.md`

## Global Constraints

- Tabs, max line 110, never import `_`. Min NVDA 2019.3 — use only `braille.handler`, `braille.TextRegion`, `handler.messageBuffer`, `handler.buffer`, `handler.update()`, `handler._messageCallLater`, `handler._resetMessageTimer` (all present 2019.3 → 2026.1).
- Never write `config.conf`.
- Exact copy: script description `"Toggle braille only"`; checkbox `"Braille only"`; announcements `"Braille only"` / `"Speech and braille"`. zh_TW: 切換僅點字 / 僅點字 / 僅點字 / 語音與點字.
- Doc line, exact, after NVDA+ALT+E / NVDA+ALT+SHIFT+E lines: `NVDA+ALT+B: switch between speech and braille output and braille-only output`; zh_TW `NVDA+ALT+B：切換語音與點字輸出或僅點字輸出`. Plus readme sentence (en): `In braille-only mode, the rendered note view (NVDA+ALT+SPACE) and the title of an app opened with NVDA+ALT+F are still spoken by NVDA.` (zh: `在僅點字模式下，轉譯的筆記檢視（NVDA+ALT+SPACE）以及以 NVDA+ALT+F 開啟的程式標題仍會由 NVDA 朗讀。`) — readmes only, not buildVars.
- `buildVars.py` description must byte-match the zh_TW po msgid; rebuild with `scons -c && scons`.

## Review Focus

- NVDA's own message (e.g. NVDA+T title) arriving while an Invisinote message is held → NVDA's message must time out normally (identity check, not a flag).
- Panning a long held message (read whole note) → never times out.
- `_messageCallLater` already running from an earlier NVDA message when Invisinote shows one → it is stopped, so it can't dismiss the held message.
- Braille handler absent/no display (`braille.handler` None or display "noBraille") → no exception; braille-only simply shows nothing.
- `terminate()` / NVDA+CTRL+F3 reload → original `_resetMessageTimer` restored exactly once (no double wrap).

---

### Task 1: `_braille.py` hold logic

**Files:**
- Create: `addon/globalPlugins/invisinote/_braille.py`
- Test: `tests/test_braille_hold.py` (fake handler with `messageBuffer` (has `regions` list, `clear()`, `update()`), `buffer`, `update()`, `_messageCallLater` (fake with `Stop()`), `_resetMessageTimer`; fake region class recording `update()`)

**Interfaces:**
- Produces:
  - `show_held(handler, text, region_cls) -> object | None` — displays `text` in `handler.messageBuffer` per the spec's replicated `message()` body, stops and clears `handler._messageCallLater`, returns the region (None and no-op if `handler` is None or `text` falsy).
  - `install_hold(handler, is_held) -> Callable[[], None]` — wraps `handler._resetMessageTimer` on the instance; wrapper: if `is_held()` → stop/clear `_messageCallLater`, return; else call original. Returns an `uninstall()` restoring the original. `is_held` is a zero-arg callable.
  - `region_is_current(handler, region) -> bool` — `region is not None and handler.buffer is handler.messageBuffer and bool(handler.messageBuffer.regions) and handler.messageBuffer.regions[0] is region` (identity, never `==`).

- [ ] **Step 1: Write failing tests**
  - `test_show_held_displays_text_and_switches_buffer` — after call, `messageBuffer.regions == [returned_region]`, region.text == "hello", region updated, `handler.buffer is handler.messageBuffer`, `handler.update` called.
  - `test_show_held_stops_pending_timer` — pre-set fake `_messageCallLater`; after call it was `Stop()`ped and attr is None.
  - `test_show_held_noop_without_handler_or_text` — `show_held(None, "x", R) is None`; `show_held(h, "", R) is None` and buffer untouched.
  - `test_wrapper_suppresses_timer_while_held` — install with `is_held=lambda: True`; calling `handler._resetMessageTimer()` does not call original.
  - `test_wrapper_passes_through_when_not_held` — `is_held=lambda: False` → original called once.
  - `test_region_is_current_by_identity` — true for the shown region; false after `messageBuffer.regions` replaced by another region; false when `handler.buffer` is a different buffer.
  - `test_uninstall_restores_original` — after `uninstall()`, `handler._resetMessageTimer` is the original bound method again.
- [ ] **Step 2: Run** `python -m unittest tests.test_braille_hold -v` — Expected: FAIL (`No module named '_braille'`).
- [ ] **Step 3: Implement** the three functions in `_braille.py` (stdlib only; no NVDA imports).
- [ ] **Step 4: Run** `python -m unittest discover tests` — Expected: all pass (10 existing + 7 new).
- [ ] **Step 5: Commit** `Add braille hold helpers for braille-only output`.

### Task 2: Wire braille-only into the plugin

**Files:**
- Modify: `addon/globalPlugins/invisinote/__init__.py`, `readme.md`, `addon/doc/zh_TW/readme.md`, `buildVars.py`, `addon/locale/zh_TW/LC_MESSAGES/nvda.po`

**Interfaces:**
- Consumes: Task 1's `show_held`, `install_hold`, `region_is_current`.
- Produces: `GlobalPlugin.brailleOnly: bool`, `GlobalPlugin._report(text)`, `script_toggle_braille_only`, `apply_settings(paths, file_types, cycle_encodings, braille_only)`.

- [ ] **Step 1: State + persistence.** `import braille`, `from . import _braille`. In `__init__`: `self.brailleOnly = False`, `self.brailleOnlyFile = os.path.join(self.configFolder, "braille_only.txt")`, load (`"1"` → True; missing/other → False); `self._heldRegion = None`; `self._uninstallHold = _braille.install_hold(braille.handler, lambda: _braille.region_is_current(braille.handler, self._heldRegion))` guarded by `try/except Exception` (log, set to None). In `terminate()`: call `_uninstallHold` if set, then None it.
- [ ] **Step 2: `_report(text)`.** If `self.brailleOnly`: `self._heldRegion = _braille.show_held(braille.handler, text, braille.TextRegion)`; else `ui.message(text)`. Replace **every** `ui.message(` in the module with `self._report(` (module-level code has none; verify with grep → 0 remaining except inside `_report`).
- [ ] **Step 3: Toggle script** `@script(description=_("Toggle braille only"))` `script_toggle_braille_only`: flip, persist, then `self._report(_("Braille only") if self.brailleOnly else _("Speech and braille"))` (order guarantees braille-only feedback isn't spoken and the "back" message is). Gesture `"kb:NVDA+ALT+B": "toggle_braille_only"` after the NVDA+ALT+SHIFT+E entry.
- [ ] **Step 4: Settings checkbox.** In `makeSettings`, after the File types box and before the Cycle encodings helper: `self._braille_only_cb = cycle_helper.addItem(wx.CheckBox(self, label=_("Braille only")))` (create the `BoxSizerHelper` before it), checked from `plugin.brailleOnly`. `onSave` passes `self._braille_only_cb.GetValue()` as the 4th arg; `apply_settings` sets + persists `brailleOnly`.
- [ ] **Step 5: Docs + po** per Global Constraints (doc line in 3 places + po msgid/msgstr; limitation sentence in both readmes; po entries for the 4 new strings).
- [ ] **Step 6: Verify**
  Run: `ruff check . && ruff format --check addon/globalPlugins/invisinote/__init__.py addon/globalPlugins/invisinote/_braille.py tests/test_braille_hold.py && python -m unittest discover tests` — Expected: clean, all pass.
  Run: `grep -c "ui.message(" addon/globalPlugins/invisinote/__init__.py` — Expected: `1` (inside `_report`).
  Run: `scons -c && scons`, then the translation check script (every `_()` string translated; description byte-match True; manifest contains `僅點字輸出`, no `Settings live`).
- [ ] **Step 7: Commit** `Add braille-only output mode (NVDA+ALT+B)`.

### Task 3: Live NVDA verification (user)

Deploy to scratchpad (n.py with guarded `initTranslation`, plus `_braille.py`, `_launch.py`, `_window.py`); installed Invisinote disabled; full restart.
- [ ] NVDA+ALT+B → display shows "Braille only", nothing spoken; NVDA+ALT+K etc. show lines in braille, silent.
- [ ] A held line stays past 4 s; panning a long line (NVDA+ALT+SHIFT+A) never times out; next key press replaces it.
- [ ] While held, NVDA+T: NVDA's title message times out normally.
- [ ] NVDA+ALT+B again → "Speech and braille" spoken; speech returns.
- [ ] Settings checkbox reflects the mode, toggling + OK changes it; survives NVDA restart.
- [ ] NVDA+CTRL+F3 reload, then braille-only still holds (no double wrap / no errors in log).
