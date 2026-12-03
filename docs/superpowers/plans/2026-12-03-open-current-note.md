# Open Current Note Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** NVDA+ALT+F opens the note currently being browsed in its default Windows app.

**Architecture:** One new `@script` method on `GlobalPlugin` calling `os.startfile`, bound in `__gestures`; docs and zh_TW translation updated alongside.

**Tech Stack:** Python (NVDA add-on), gettext, SCons.

**Spec:** `docs/superpowers/specs/2026-12-03-open-current-note-design.md`

## Global Constraints

- Tabs for indentation, max line length 110; never import `_`.
- Success path speaks nothing (user decision). Copy, exact: `"Open current note"` (script description), `"No note to open"`, `"Could not open note"`.
- Doc line, exact: `NVDA+ALT+F: open the current note in its default app`, placed directly after the NVDA+ALT+P line. zh_TW: `NVDA+ALT+F：以預設程式開啟目前筆記`.
- `buildVars.py` `addon_description` must byte-match the zh_TW po msgid; rebuild with `scons -c && scons`.

## Review Focus

- No notes loaded yet (`self.notes` empty) → "No note to open", no exception.
- Note file deleted/renamed since load → `OSError` → "Could not open note", logged, no traceback tone.
- Extension with no associated app → Windows "How do you want to open this file?" dialog (revised after review).
- Path with spaces or non-ASCII (Chinese filenames) → `os.startfile` takes the path directly, no shell quoting.
- Chinese manifest still translated after the description edit (byte-match).

These need live NVDA (the script imports NVDA modules; the repo has no NVDA test harness), so they are covered by Task 2's manual checklist.

---

### Task 1: Script, gesture, docs, translation

**Files:**
- Modify: `addon/globalPlugins/invisinote/__init__.py` (new script after `script_open_path` ~line 341; gesture in `__gestures` after `"kb:NVDA+ALT+P"`)
- Modify: `readme.md`, `addon/doc/zh_TW/readme.md`, `buildVars.py`, `addon/locale/zh_TW/LC_MESSAGES/nvda.po`

**Interfaces:**
- Produces: `GlobalPlugin.script_open_note(self, gesture) -> None`, gesture `"kb:NVDA+ALT+F": "open_note"`.

- [ ] **Step 1: Implement `script_open_note`** decorated `@script(description=_("Open current note"))`. If `not self.notes`: `ui.message(_("No note to open"))`. Else `os.startfile(self.notes[self.currentNoteIndex])`; on `OSError` → `log.exception("invisinote: could not open note")` and `ui.message(_("Could not open note"))`. No message on success.
- [ ] **Step 2: Add gesture** `"kb:NVDA+ALT+F": "open_note"` after the NVDA+ALT+P entry.
- [ ] **Step 3: Docs** — add the exact doc line after NVDA+ALT+P in `readme.md` (`* ` bullet), `addon/doc/zh_TW/readme.md` (zh line), and `buildVars.py` description (`- ` bullet).
- [ ] **Step 4: po** — add the same `- NVDA+ALT+F: ...\n` line to the description msgid (after NVDA+ALT+P) and the zh line to its msgstr; add entries `"Open current note"` → `開啟目前筆記`, `"No note to open"` → `沒有可開啟的筆記`, `"Could not open note"` → `無法開啟筆記`.
- [ ] **Step 5: Verify**
  Run: `ruff check . && ruff format --check . && python -m unittest discover tests`
  Expected: no lint errors; existing tests pass.
  Run: `scons -c && scons` then `python -c "t=open('addon/locale/zh_TW/manifest.ini',encoding='utf-8').read(); print('以預設程式開啟目前筆記' in t, 'Settings live' in t)"`
  Expected: `True False`.
  Run an AST/po cross-check: every `_()` string in `__init__.py` has a po msgid with non-empty msgstr.
  Expected: no missing strings.
- [ ] **Step 6: Commit**
  `git add` the six files and the spec/plan; message `Add NVDA+ALT+F to open the current note in its default app`.

### Task 2: Live NVDA verification (user)

- [ ] Before NVDA+ALT+N: NVDA+ALT+F says "No note to open".
- [ ] After loading, NVDA+ALT+F opens the note; only the app's title is announced (no Invisinote speech).
- [ ] A note with spaces/Chinese in its name opens.
- [ ] Delete a loaded note in Explorer, press NVDA+ALT+F → "Could not open note", no error tone.
- [ ] (If you use script types) a .bat note opens in Notepad, not run.
- [ ] NVDA+ALT+F appears in Input Gestures under invisinote as "Open current note".
