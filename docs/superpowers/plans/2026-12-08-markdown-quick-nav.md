# Markdown Quick Navigation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace NVDA+ALT+Space's rendered browse-mode window with a toggled mode where single-letter keys jump through the current note's raw Markdown in memory.

**Architecture:** A new stdlib-only module `_mdnav.py` finds elements in a list of note lines (unit-tested without NVDA). The plugin binds the letter gestures only while the mode is on, moves its existing line/char position, and reports raw text through `_report`. The vendored Python-Markdown library and `_window.py` are deleted.

**Tech Stack:** Python 3 (NVDA add-on), wx, gettext, unittest, ruff, scons.

**Spec:** `docs/superpowers/specs/2026-12-08-markdown-quick-nav-design.md`

## Global Constraints

- Branch `markdown-quick-nav` (already created from `braille-only`). Never rewrite git history.
- NVDA support floor stays `2019.3.0`; no APIs newer than that without a guarded fallback.
- Tabs for indentation, max line length 110; `_` etc. are builtins — never import them.
- Every user-visible string wrapped in `_()`; zh_TW translation for each new string.
- Note content and "not found" messages go through `self._report` (braille-only aware). Mode on/off cues never go through `_report`.
- Mode cue: if `config.conf["virtualBuffers"]["passThroughAudioIndication"]`, play `waves/browseMode.wav` (on) / `waves/focusMode.wav` (off) from `globalVars.appDir`, no message; else `ui.message(_("Markdown navigation on"))` / `ui.message(_("Markdown navigation off"))`.
- Escape is never bound. Letter scripts have no `@script` description.
- No version bump (release-time task).
- Commit message trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. Windows line endings: plugin lines keep `"\r\n"`/`"\n"` (`splitlines(keepends=True)`); patterns must match as if stripped, and a reported line must not carry the newline. → Task 1 `test_crlf_lines`.
2. Hash text that isn't a heading (`#hashtag`, `#` inside a fenced code block) must not be found by H. → Task 1 `test_hashtag_and_fenced_hash_not_headings`.
3. An unclosed code fence hides everything after it from other kinds, but C still finds the fence. → Task 1 `test_unclosed_fence_runs_to_end`.
4. K repeatedly on one line with several links, a link inside inline code, and an image: K must step link to link, skip code and images, never loop on the same link. → Task 1 `test_link_stepping_same_line`.
5. Mode left on when the plugin is reloaded (NVDA+CTRL+F3) or terminated: letter keys must not stay captured. → Task 2 `terminate` unbinds; checked live in Task 4 step "reload while on".

---

### Task 1: `_mdnav` element finder

**Files:**
- Create: `addon/globalPlugins/invisinote/_mdnav.py`
- Test: `tests/test_mdnav.py` (same sys.path header as `tests/test_braille_hold.py`)

**Interfaces:**
- Produces:
  - `KINDS = ("heading", "list_item", "list", "table", "quote", "code")`
  - `find_block(lines: list[str], start: int, direction: int, kind: str, level: int | None = None) -> int | None` — index of the target line, searching strictly after (`direction=1`) or before (`-1`) `start`; `level` only for `"heading"` (1–6). Lines may end with `"\n"` or `"\r\n"`.
  - `find_link(lines: list[str], line_index: int, char_index: int, direction: int) -> tuple[int, int, str] | None` — `(line, char_start, raw_text)` of the next link starting strictly after `char_index` on `line_index` (or previous: strictly before), else on following/preceding lines.

Element rules are the spec's "What counts as each element" section verbatim — implement exactly those (fences with same char and ≥ length close; ATX; setext title line with `=`→1, `-`→2, `---` after blank is a rule; list items incl. `1)`; hr `---`/`***` not a list item; list = item whose previous non-blank line is neither an item nor an indented continuation; table = `|` line followed by delimiter row, plus following `|` lines; quote ≤3 spaces `>`; links: inline, `[text][ref]`, `<https://…>`, bare `http://`/`https://`/`www.`; not images, not inside `` `…` ``; a `[ref]: url` definition line contains no links at all, not even its bare URL). Nothing inside a fenced block matches any kind except `"code"` (the opening fence line).

Multi-line block kinds (`list`, `table`, `quote`, `code`): forward from inside a block skips to the next block; backward from inside a block (not on its first line) returns that block's first line.

- [ ] **Step 1: Write the failing tests** in `tests/test_mdnav.py`:

```python
NOTE = [
	"# Title\n",            # 0
	"intro #hashtag\n",     # 1
	"\n",                   # 2
	"Sub\n",                # 3  setext level 2 title
	"---\n",                # 4
	"- one\n",              # 5  list A start
	"- two\n",              # 6
	"\n",                   # 7
	"1) three\n",           # 8  same list (blank gap only after list item)
	"para\n",               # 9
	"\n",                   # 10
	"* again\n",            # 11 list B start
	"```py\n",              # 12 code start
	"# not heading\n",      # 13
	"```\n",                # 14
	"> quote a\n",          # 15
	"> quote b\n",          # 16
	"| a | b |\n",          # 17 table start
	"|---|:-:|\n",          # 18
	"| 1 | 2 |\n",          # 19
	"## Two\n",             # 20
	"\n",                   # 21
	"***\n",                # 22 rule, not list
]

def test_headings_forward_and_levels(self):
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "heading"), 3)
	self.assertEqual(_mdnav.find_block(NOTE, 3, 1, "heading"), 20)
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "heading", 2), 3)
	self.assertIsNone(_mdnav.find_block(NOTE, 0, 1, "heading", 1))
	self.assertEqual(_mdnav.find_block(NOTE, 20, -1, "heading"), 3)
	self.assertIsNone(_mdnav.find_block(NOTE, 0, -1, "heading"))  # exclusive start

def test_hashtag_and_fenced_hash_not_headings(self):
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "heading"), 3)     # line 1 skipped
	self.assertEqual(_mdnav.find_block(NOTE, 12, 1, "heading"), 20)  # skips line 13

def test_lists_and_items(self):
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "list"), 5)
	self.assertEqual(_mdnav.find_block(NOTE, 6, 1, "list"), 11)   # 8 is same list
	self.assertEqual(_mdnav.find_block(NOTE, 8, -1, "list"), 5)   # back to block start
	self.assertEqual(_mdnav.find_block(NOTE, 6, 1, "list_item"), 8)
	self.assertIsNone(_mdnav.find_block(NOTE, 11, 1, "list_item"))  # *** is a rule

def test_table_quote_code(self):
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "table"), 17)
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "quote"), 15)
	self.assertIsNone(_mdnav.find_block(NOTE, 15, 1, "quote"))    # 16 is same quote
	self.assertEqual(_mdnav.find_block(NOTE, 16, -1, "quote"), 15)
	self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "code"), 12)
	self.assertIsNone(_mdnav.find_block(NOTE, 12, 1, "code"))     # closing fence is not a block

def test_crlf_lines(self):
	lines = ["text\r\n", "## Two\r\n", "- a\r\n"]
	self.assertEqual(_mdnav.find_block(lines, 0, 1, "heading", 2), 1)
	self.assertEqual(_mdnav.find_block(lines, 0, 1, "list_item"), 2)

def test_unclosed_fence_runs_to_end(self):
	lines = ["x\n", "~~~~\n", "# hidden\n", "~~~\n", "- hidden\n"]
	self.assertEqual(_mdnav.find_block(lines, 0, 1, "code"), 1)
	self.assertIsNone(_mdnav.find_block(lines, 0, 1, "heading"))
	self.assertIsNone(_mdnav.find_block(lines, 0, 1, "list_item"))

def test_link_stepping_same_line(self):
	lines = [
		"See [A](http://a) and `[no](x)` ![img](p.png) [B][r] <https://c>\n",
		"[r]: http://ref\n",
		"bare https://d.example and www.e.example\n",
	]
	self.assertEqual(_mdnav.find_link(lines, 0, 0, 1), (0, 4, "[A](http://a)"))
	self.assertEqual(_mdnav.find_link(lines, 0, 4, 1)[2], "[B][r]")
	self.assertEqual(_mdnav.find_link(lines, 0, lines[0].index("[B]"), 1)[2], "<https://c>")
	nxt = _mdnav.find_link(lines, 0, lines[0].index("<https"), 1)
	self.assertEqual(nxt, (2, 5, "https://d.example"))           # line 1 definition skipped
	self.assertEqual(_mdnav.find_link(lines, 2, 5, 1)[2], "www.e.example")
	self.assertEqual(_mdnav.find_link(lines, 2, 5, -1)[2], "<https://c>")
	self.assertIsNone(_mdnav.find_link(lines, 0, 4, -1))
	self.assertIsNone(_mdnav.find_link(lines, 0, 0, -1))
```

- [ ] **Step 2: Run** `python -m unittest tests.test_mdnav -v` — Expected: FAIL (`No module named '_mdnav'`).
- [ ] **Step 3: Implement** `_mdnav.py` (stdlib `re` only, no NVDA imports) with the interfaces above. Compute a per-call classification of all lines (fence mask first, then kinds); notes are small, no caching needed. Bare-URL match must not re-match the URL inside an inline link or autolink already found on that line (dedupe overlapping spans, keep the earliest/outermost); trailing `.,;:!?)` is not part of a bare URL.
- [ ] **Step 4: Run** `python -m unittest discover tests -v` — Expected: all pass.
- [ ] **Step 5: Lint** `ruff check . && ruff format --check addon/globalPlugins/invisinote/_mdnav.py tests/test_mdnav.py` — Expected: clean.
- [ ] **Step 6: Commit** `git add addon/globalPlugins/invisinote/_mdnav.py tests/test_mdnav.py && git commit -m "Add Markdown element finder for quick navigation"`

---

### Task 2: Mode, keys, cues, and removal of the rendered view

**Files:**
- Modify: `addon/globalPlugins/invisinote/__init__.py`
- Delete: `addon/globalPlugins/invisinote/_window.py`, `addon/globalPlugins/invisinote/_vendor/` (whole tree), `tests/test_window_select.py`

**Interfaces:**
- Consumes: `_mdnav.find_block`, `_mdnav.find_link` (Task 1).
- Produces (used by Task 3):
  - `self.markdownNav: bool` (init `False`, never persisted)
  - `self._set_markdown_nav(on: bool, cue: bool = True) -> None` — binds/unbinds the letter gestures, records `self._markdownNavFocus = api.getFocusObject()` when turning on, and plays the mode cue if `cue` and the state actually changed. Idempotent.
  - `self._mode_cue(on: bool) -> None` — the cue per Global Constraints.

- [ ] **Step 1: Delete the rendered view.** Remove `_window` from the relative import, the `_VENDOR_DIR` block, the three `_RENDER_*` constants, `_render_markdown`, `_hide_render_window`, `script_render_markdown`, and its `__gestures` entry; drop `import sys`/`import time` if now unused. `git rm -r addon/globalPlugins/invisinote/_vendor addon/globalPlugins/invisinote/_window.py tests/test_window_select.py`.
- [ ] **Step 2: Add the gesture table** as a module constant `_MD_GESTURES: dict[str, str]` mapping identifier → script name (no `script_` prefix):
  `kb:h`→`md_heading_next`, `kb:shift+h`→`md_heading_previous`, `kb:1`…`kb:6`→`md_heading1_next`…`md_heading6_next`, `kb:shift+1`…`kb:shift+6`→`md_heading1_previous`…, `kb:k`/`kb:shift+k`→`md_link_next`/`md_link_previous`, `kb:i`→`md_list_item_*`, `kb:l`→`md_list_*`, `kb:t`→`md_table_*`, `kb:q`→`md_quote_*`, `kb:c`→`md_code_*`. Main-row digits only.
- [ ] **Step 3: Add the not-found messages** as a function `_md_not_found(kind: str, direction: int, level: int | None) -> str` returning full translatable sentences (one `_()` per sentence, not concatenated): `no next heading` / `no previous heading`, `no next heading level {}` / `no previous heading level {}` (`.format(level)`), `no next link`, `no next list item`, `no next list`, `no next table`, `no next block quote`, `no next code block`, and the matching "previous" forms.
- [ ] **Step 4: Implement the scripts.** `script_toggle_markdown_nav` with `@script(description=_("Toggle Markdown navigation"))`, bound `"kb:NVDA+ALT+SPACE": "toggle_markdown_nav"`. Turning on with `not self.notes` → `self._report(_("No note loaded"))`, stays off; turning off always works. The 24 letter scripts are undecorated `script_md_*` methods (generate them in a class-body loop or write them out — builder's choice) that call:
  - `self._md_block(kind, direction, level=None)`: if `not self.notes` → `_report(_("No notes"))`; if note has no non-blank line → `_report(_("Empty note"))`; else `find_block(self.currentNoteLines, self.currentLineIndex, direction, kind, level)`; hit → `_set_current_line(i)`, clear `selectionStart`/`selectionEnd`, `_report(self._current_line())`; miss → `_report(_md_not_found(...))`, position unchanged.
  - `self._md_link(direction)`: same guards; hit `(line, char, text)` → set line via `_set_current_line(line)` if different, then `currentCharIndex = char`, `_update_word_index_from_char()`, clear selection, `_report(text)`.
- [ ] **Step 5: Implement `_set_markdown_nav` / `_mode_cue`** using `self.bindGesture(identifier, name)` for each `_MD_GESTURES` entry on, `self.removeGestureBinding(identifier)` off (both on `baseObject.ScriptableObject`; confirm they exist in NVDA 2019.3 source — if `removeGestureBinding` is missing, swallow `LookupError`/`AttributeError` and instead override `getScript` to return `None` for `_MD_GESTURES` names while off). `terminate()` calls `self._set_markdown_nav(False, cue=False)` before `super().terminate()`. Needs `import nvwave`.
- [ ] **Step 6: Run** `ruff check . && ruff format --check addon/globalPlugins/invisinote/__init__.py && python -m unittest discover tests` — Expected: clean, all pass (window tests gone).
- [ ] **Step 7: Commit** `git add -A addon tests && git commit -m "Replace rendered Markdown view with in-memory quick navigation"`

---

### Task 3: Auto-off (setting, focus, folder switch, reload)

**Files:**
- Modify: `addon/globalPlugins/invisinote/__init__.py`

**Interfaces:**
- Consumes: `self.markdownNav`, `self._set_markdown_nav(on, cue)`, `self._mode_cue(on)` (Task 2).
- Produces: `self.markdownNavAutoOff: bool`, persisted in `markdown_nav_auto_off.txt` in `self.configFolder` (`"1"`/`"0"`, missing file → `True`); `apply_settings(paths, file_types, cycle_encodings, braille_only, markdown_nav_auto_off)`.

- [ ] **Step 1: Setting.** `_load_markdown_nav_auto_off` / `_persist_markdown_nav_auto_off` mirroring the braille-only pair. In `makeSettings`, add `wx.CheckBox(self, label=_("Turn off Markdown navigation when focus moves"))` via `cycle_helper.addItem` directly after the Braille only checkbox (before Cycle encodings), initialised from the plugin (default checked). `onSave` passes its value; `apply_settings` stores and persists it.
- [ ] **Step 2: Focus.** Add `def event_gainFocus(self, obj, nextHandler)`: call `nextHandler()` first; then if `self.markdownNav and self.markdownNavAutoOff and obj != self._markdownNavFocus` → `self._set_markdown_nav(False)`. Wrap the comparison in `try/except Exception` (log `debugWarning`) so a dead object never breaks focus handling.
- [ ] **Step 3: Folder switch and reload.** In `script_previous_folder` / `script_next_folder`, only on the branch where the folder actually changes, call `self._set_markdown_nav(False)` (cue only fires if it was on) **before** `self._report(...)`. In `script_load_notes`, call `self._set_markdown_nav(False)` before `self._report(self._load_notes())`. Note switches (`script_next_note` / `script_previous_note`) and encoding cycles leave the mode alone.
- [ ] **Step 4: Run** `ruff check . && ruff format --check addon/globalPlugins/invisinote/__init__.py && python -m unittest discover tests` — Expected: clean, all pass.
- [ ] **Step 5: Commit** `git commit -am "Turn Markdown navigation off on focus move, folder switch and reload"`

---

### Task 4: Docs, translations, build, live verification

**Files:**
- Modify: `addon/doc/en/readme.md`, `addon/doc/zh_TW/readme.md`, `buildVars.py`, `addon/locale/zh_TW/LC_MESSAGES/nvda.po`

- [ ] **Step 1: English docs.** In `readme.md` and the `buildVars.py` description, replace the NVDA+ALT+Space line with `NVDA+ALT+Space: turn Markdown navigation on or off`, and add a "Markdown navigation" section listing the key table from the spec (H, 1–6, K, I, L, T, Q, C; Shift goes back), that raw lines/link text are read, that the mode turns off on folder switch, reload, and (setting) focus move but stays on across notes, and that the on/off cue follows NVDA's "Audio indication of focus and browse modes" setting. Add the **Turn off Markdown navigation when focus moves** setting bullet after Braille only. Remove "the rendered note view (NVDA+ALT+SPACE) and" from the braille-only limitation sentence.
- [ ] **Step 2: zh_TW.** Mirror Step 1 in `addon/doc/zh_TW/readme.md`. In the po: update the description msgid so it byte-matches the new `buildVars.py` text and translate it; delete the `Render note as markdown` and `Markdown rendering unavailable` entries; add msgid/msgstr for every new `_()` string from Tasks 2–3 (toggle description, on/off messages, "No note loaded", setting label, all `_md_not_found` sentences). Verify with an AST/po comparison script that every `_()` literal in `__init__.py` has a non-empty zh_TW msgstr (see the gettext-gotchas approach).
- [ ] **Step 3: Build** `scons -c && scons` — Expected: `invisinote-<version>.nvda-addon` produced; `unzip -l` shows no `_vendor/` and no `_window.py`.
- [ ] **Step 4: Commit** `git add -A addon/doc buildVars.py addon/locale && git commit -m "Document Markdown navigation; update zh_TW translations"`
- [ ] **Step 5: Live NVDA check** (scratchpad rig, full NVDA restart, Debug log): toggle on/off with the audio-indication setting on (sounds) and off (spoken+brailled words); with a note open in Notepad focused, H/1–6/K/I/L/T/Q/C and Shift forms read raw lines / link text and "no next …" at the ends; unmapped letters and Escape still reach Notepad; Alt+Tab turns it off (checkbox on) and does not (checkbox off); folder switch and NVDA+ALT+N turn it off with the cue before the folder report; note switch keeps it on; braille-only on: jump text braille-only, cue still audible/brailled; **reload while on** (NVDA+CTRL+F3) leaves H typing normally; no window ever opens. Report results to the user before claiming done.
