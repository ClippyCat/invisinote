# Markdown Navigator Parity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every Markdown navigation command behave exactly like the Markdown Navigator add-on, over Invisinote's in-memory note, by copying its recognition code and porting its movement logic.

**Architecture:** Upstream `patterns.py` is copied unchanged as `_mnpatterns.py` (with its upstream unit tests). `_mdnav.py` is rewritten as a pure adapter that ports `navigator.py`'s movement functions onto `lines: list[str]` and a (line, char) position, returning hits or message keys. `__init__.py` binds the full key set while the mode is on, traps other characters, and maps adapter results to Invisinote state and `_report`.

**Tech Stack:** Python 3.11 (NVDA 2024.1+), wx, gettext, unittest, ruff, scons.

**Spec:** `docs/superpowers/specs/2026-12-08-markdown-navigator-parity-design.md`

## Global Constraints

- Branch `markdown-navigator-parity` (already created from `markdown-quick-nav`). Never rewrite git history.
- `buildVars.py` `addon_minimumNVDAVersion` = `"2024.1.0"`.
- Upstream source: <https://github.com/cary-rowen/markdownNavigator> at commit `777d3bb8e16f97cd81c372c1ebe99d3ea9724c26`; fetch with `gh api "repos/cary-rowen/markdownNavigator/contents/<path>?ref=<commit>" --jq .content | base64 -d`.
- `_mnpatterns.py` body byte-identical to upstream `patterns.py`; only a header comment is added (source repo, commit, licence GPL-2.0-or-later, "copied unchanged"). Keep its copyright line.
- Behaviour, spoken text and "not found" wording match upstream `navigator.py` exactly (installed copy at `%APPDATA%\nvda\addons\markdownNavigator\globalPlugins\markdownNavigator\navigator.py` is the readable reference; same logic as the pinned commit).
- No window ever opens from Invisinote code (NVDA+K twice reports again instead of `browseableMessage`).
- Note content and messages via `self._report`; mode cue unchanged; selection markers cleared on every movement.
- Tabs, line length 110, `_` builtin, every user-visible string in `_()` with a zh_TW translation.
- Commit trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. No version bump.

## Review Focus

1. Empty note (`lines == []`) or a single blank line: every adapter function returns `None` / a message key, never raises. → Task 2 `test_empty_note_never_raises`.
2. Last line with no trailing newline: inline offsets and line regexes (e.g. `RE_SEPARATOR` with `\s*$`) behave as on newline-terminated lines. → Task 2 `test_last_line_without_newline`.
3. Comma when the block runs to the end of the note (`getBlockBoundary` returns `nLines`): lands on the last line, no IndexError. → Task 2 `test_block_end_at_document_end`.
4. Table position at char 0 and past the last cell: picks column 0 / last column as upstream `getTableContext`. → Task 2 `test_table_column_from_char`.
5. Space/Enter with the char index on the link's closing `)` (inside) vs one past it (outside → pass through). → Task 2 `test_link_at_boundaries`.

---

### Task 1: Copy upstream `patterns.py` and its unit tests

**Files:**
- Create: `addon/globalPlugins/invisinote/_mnpatterns.py`
- Create: `tests/test_mnpatterns_block.py`, `tests/test_mnpatterns_link.py`, `tests/test_mnpatterns_table.py` (from upstream `tests/unit/test_block_navigation.py`, `test_link_navigation.py`, `test_table_navigation.py`)
- Modify: `buildVars.py` (minimum version only)

**Interfaces:**
- Produces: module `_mnpatterns` with upstream's public names unchanged (`RE_HEADING`, `getHeadingRegex`, `RE_LIST_ITEM`, `RE_BLOCKQUOTE`, `RE_TABLE`, `RE_CODE_BLOCK`, `RE_INLINE_CODE`, `RE_LINK`, `RE_IMAGE`, `RE_SEPARATOR`, `RE_CHECKBOX`, `RE_BOLD`, `RE_ITALIC`, `RE_STRIKETHROUGH`, `RE_FOOTNOTE`, `RE_LATEX_MATH`, `getMarkdownLinkAtOffset`, `findHeadingAnchor`, `getListBlockStarts`, `getBlockBoundary`, `parseTableRow`, `getTableContext`, `getTableCellForMovement`).

- [ ] **Step 1: Copy the three upstream test files** into the paths above. Only change: the `PATTERNS_PATH` line points at `Path(__file__).parents[1] / "addon" / "globalPlugins" / "invisinote" / "_mnpatterns.py"`. Add a header comment naming the upstream file, commit and licence.
- [ ] **Step 2: Run** `python -m unittest tests.test_mnpatterns_block tests.test_mnpatterns_link tests.test_mnpatterns_table -v` — Expected: ERROR (file `_mnpatterns.py` not found).
- [ ] **Step 3: Copy upstream `addon/globalPlugins/markdownNavigator/patterns.py`** to `_mnpatterns.py`, prepend the header comment, change nothing else. Verify: `diff <(tail -n +<header lines+1> _mnpatterns.py) <(upstream patterns.py)` → no output. Exclude `_mnpatterns.py` and the three test files from ruff format/lint if upstream style differs (add to `pyproject.toml` `[tool.ruff] extend-exclude`), so the copy stays byte-identical.
- [ ] **Step 4: Set** `addon_minimumNVDAVersion` to `"2024.1.0"` in `buildVars.py`.
- [ ] **Step 5: Run** `python -m unittest discover tests` and `ruff check .` — Expected: all pass, clean.
- [ ] **Step 6: Commit** `git add -A addon/globalPlugins/invisinote/_mnpatterns.py tests/test_mnpatterns_*.py buildVars.py pyproject.toml && git commit -m "Copy Markdown Navigator patterns and tests; require NVDA 2024.1"`

---

### Task 2: Rewrite `_mdnav.py` as a port of `navigator.py`'s movement logic

**Files:**
- Rewrite: `addon/globalPlugins/invisinote/_mdnav.py`
- Replace: `tests/test_mdnav.py` (old recognition tests are deleted; new ones test the port)

**Interfaces:**
- Consumes: `_mnpatterns` (Task 1).
- Produces (all pure; `lines` = note lines with line endings kept; `line`, `char` = Invisinote position; a missing line reads as `""`):
  - `Hit = namedtuple("Hit", "line char text")` — `char is None` means a line hit (caller resets char/word and reports the whole line); otherwise an inline hit (caller sets char, reports `text`).
  - `find_line(lines, line, direction, regex) -> Hit | None` — port of `_navigateFast` with `focus_element=False` (H, 1–6, I, S, X): first line after/before `line` where `regex.search` matches.
  - `find_inline(lines, line, char, direction, regex) -> Hit | None` — port of `_navigateFast` with `focus_element=True` (K, G, B, E, D, F, M): match on the current line starting after/before `char`, else first/last match on following/preceding lines; `text = m.group()`.
  - `find_block(lines, line, direction, regex) -> Hit | None` — port of `_navigateBlockFast` (T, Q, and L when `regex is _mnpatterns.RE_LIST_ITEM` → `getListBlockStarts`).
  - `find_code(lines, line, char, direction) -> Hit | None` — port of `_navigateCodeFast` (C), including its boundary/skip rules and inline-code hits.
  - `block_boundary(lines, line, direction) -> Hit | None` — `getBlockBoundary`; a target of `len(lines)` lands on the last line (`Hit(len(lines) - 1, None, ...)`); `None` = "not inside a list, table, or blockquote".
  - `link_at(lines, line, char) -> tuple[int, int, str, str] | None` — `getMarkdownLinkAtOffset(line text, char)`.
  - `anchor_line(lines, anchor) -> int | None` — `findHeadingAnchor`.
  - `table_move(lines, line, char, row_offset=0, column_offset=0, to_edge=False) -> Hit | str` — `Hit(row_line, cell["content_start"], cell["text"])`, or `"not_in_table"` / `"edge"`.
  - `table_read(lines, line, char, axis, start_at_first) -> tuple[list[str], tuple[int, int]] | str` — cell texts (`""` for empty) along `"row"`/`"column"` per `_markdownTableSayAll`, plus `(line, char)` of the last cell read; or `"not_in_table"`.

- [ ] **Step 1: Write the failing tests** in `tests/test_mdnav.py` (fixture `DOC` below, lines keep `"\n"`). Derive any further expected values by reading `navigator.py`, not from the implementation:

```python
DOC = [
	"# Title\n",                          # 0
	"Text with **bold** and *it* and ~~gone~~ and [^1] and $x$.\n",  # 1
	"See [A](https://a.example) and ![pic](p.png) and `code`.\n",   # 2
	"\n",                                 # 3
	"- one\n",                            # 4
	"  - nested\n",                       # 5
	"- two\n",                            # 6
	"- [ ] task\n",                       # 7
	"\n",                                 # 8
	"---\n",                              # 9
	"> quote a\n",                        # 10
	"> quote b\n",                        # 11
	"| Name | Role |\n",                  # 12
	"| ---- | ---- |\n",                  # 13
	"| Ada  |      |\n",                  # 14
	"```python\n",                        # 15
	"# not heading per fence? (upstream H ignores fences)\n",  # 16
	"```\n",                              # 17
	"## Two {#two}\n",                    # 18
	"[jump](#two)",                       # 19 no trailing newline
]
P = _mnpatterns

def test_line_kinds(self):
	self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_HEADING), _mdnav.Hit(16, None, DOC[16]))  # upstream quirk
	self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.getHeadingRegex(2)).line, 18)
	self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_LIST_ITEM).line, 4)
	self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_SEPARATOR).line, 9)
	self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_CHECKBOX).line, 7)
	self.assertIsNone(_mdnav.find_line(DOC, 0, -1, P.RE_HEADING))

def test_inline_kinds(self):
	self.assertEqual(_mdnav.find_inline(DOC, 0, 0, 1, P.RE_BOLD), _mdnav.Hit(1, DOC[1].index("**"), "**bold**"))
	self.assertEqual(_mdnav.find_inline(DOC, 1, 0, 1, P.RE_STRIKETHROUGH).text, "~~gone~~")
	self.assertEqual(_mdnav.find_inline(DOC, 1, 0, 1, P.RE_FOOTNOTE).text, "[^1]")
	self.assertEqual(_mdnav.find_inline(DOC, 1, 0, 1, P.RE_LATEX_MATH).text, "$x$")
	link = _mdnav.find_inline(DOC, 1, 0, 1, P.RE_LINK)
	self.assertEqual((link.line, link.text), (2, "[A](https://a.example)"))
	self.assertEqual(_mdnav.find_inline(DOC, 2, link.char, 1, P.RE_IMAGE).text, "![pic](p.png)")
	self.assertEqual(_mdnav.find_inline(DOC, 2, link.char, 1, P.RE_LINK).line, 19)  # image is not a link

def test_blocks_and_lists(self):
	self.assertEqual(_mdnav.find_block(DOC, 0, 1, P.RE_LIST_ITEM).line, 4)
	self.assertEqual(_mdnav.find_block(DOC, 4, 1, P.RE_LIST_ITEM).line, 5)   # nested list starts a list
	self.assertEqual(_mdnav.find_block(DOC, 0, 1, P.RE_TABLE).line, 12)
	self.assertEqual(_mdnav.find_block(DOC, 0, 1, P.RE_BLOCKQUOTE).line, 10)
	self.assertEqual(_mdnav.find_block(DOC, 11, -1, P.RE_BLOCKQUOTE).line, 10)

def test_code(self):
	self.assertEqual(_mdnav.find_code(DOC, 0, 0, 1), _mdnav.Hit(2, DOC[2].index("`code`"), "`code`"))
	self.assertEqual(_mdnav.find_code(DOC, 3, 0, 1).line, 15)

def test_block_end_at_document_end(self):
	lines = ["> a\n", "> b"]
	self.assertEqual(_mdnav.block_boundary(lines, 0, 1).line, 1)
	self.assertEqual(_mdnav.block_boundary(DOC, 11, -1).line, 10)
	self.assertIsNone(_mdnav.block_boundary(DOC, 0, 1))

def test_link_at_boundaries(self):
	close = DOC[19].index(")")
	self.assertEqual(_mdnav.link_at(DOC, 19, close)[2], "#two")
	self.assertIsNone(_mdnav.link_at(DOC, 19, close + 1))
	self.assertEqual(_mdnav.anchor_line(DOC, "two"), 18)

def test_table_column_from_char(self):
	self.assertEqual(_mdnav.table_move(DOC, 12, 0, column_offset=1).text, "Role")
	self.assertEqual(_mdnav.table_move(DOC, 12, 999, row_offset=1).line, 13)  # last column, next row
	self.assertEqual(_mdnav.table_move(DOC, 12, 0, column_offset=-1), "edge")
	self.assertEqual(_mdnav.table_move(DOC, 0, 0, row_offset=1), "not_in_table")
	cells, last = _mdnav.table_read(DOC, 14, 0, "row", start_at_first=True)
	self.assertEqual(cells, ["Ada", ""])

def test_empty_note_never_raises(self):
	for lines in ([], ["\n"]):
		self.assertIsNone(_mdnav.find_line(lines, 0, 1, P.RE_HEADING))
		self.assertIsNone(_mdnav.find_inline(lines, 0, 0, 1, P.RE_LINK))
		self.assertIsNone(_mdnav.find_block(lines, 0, 1, P.RE_TABLE))
		self.assertIsNone(_mdnav.find_code(lines, 0, 0, -1))
		self.assertIsNone(_mdnav.block_boundary(lines, 0, 1))
		self.assertIsNone(_mdnav.link_at(lines, 0, 0))
		self.assertEqual(_mdnav.table_move(lines, 0, 0, row_offset=1), "not_in_table")

def test_last_line_without_newline(self):
	lines = ["a\n", "***"]
	self.assertEqual(_mdnav.find_line(lines, 0, 1, P.RE_SEPARATOR).line, 1)
	self.assertEqual(_mdnav.find_inline(DOC, 18, 0, 1, P.RE_LINK), _mdnav.Hit(19, 0, "[jump](#two)"))
```

  Note on the table rows: the header-separator row `| ---- | ---- |` is a table row for upstream (`RE_TABLE` + `parseTableRow`), so row moves land on it — the tests above encode that; if `navigator.py` shows otherwise, correct the test from the source and ledger it.
- [ ] **Step 2: Run** `python -m unittest tests.test_mdnav -v` — Expected: FAIL/ERROR (old module lacks these functions).
- [ ] **Step 3: Implement** the interfaces in `_mdnav.py` by porting the named `navigator.py` methods line for line onto a `getText = lambda i: lines[i] if 0 <= i < len(lines) else ""` and a local line index (in place of `FastDocumentManager`). Where upstream moves `fdm.lineIndex` and then reads, keep the same order. Remove all old recognition code.
- [ ] **Step 4: Run** `python -m unittest discover tests -v` — Expected: all pass.
- [ ] **Step 5: Lint** `ruff check . && ruff format --check addon/globalPlugins/invisinote/_mdnav.py tests/test_mdnav.py` — Expected: clean.
- [ ] **Step 6: Commit** `git add -A addon/globalPlugins/invisinote/_mdnav.py tests/test_mdnav.py && git commit -m "Port Markdown Navigator movement logic onto in-memory notes"`

---

### Task 3: Plugin wiring — full key set, Space/Enter, NVDA+K, tables, trap

**Files:**
- Modify: `addon/globalPlugins/invisinote/__init__.py`

**Interfaces:**
- Consumes: `_mdnav.*` and `_mnpatterns` (Tasks 1–2); existing `_set_markdown_nav`, `_report`, `_set_current_line`, `_update_word_index_from_char`.

- [ ] **Step 1: Gesture table.** Replace `_MD_KEYS`/`_MD_GESTURES` with an explicit `_MD_GESTURES: dict[str, str]` (identifier → script name without `script_`), bound/unbound by the existing `_set_markdown_nav`:
  letters/digits with `kb:<k>` → `md_<name>_next`, `kb:shift+<k>` → `md_<name>_previous` for h `heading`, 1–6 `heading1`…`heading6`, i `list_item`, l `list`, t `table`, q `quote`, c `code`, s `separator`, x `checkbox`, k `link`, g `image`, b `bold`, e `italic`, d `strikethrough`, f `footnote`, m `math`; `kb:,` → `md_block_end`, `kb:shift+,` → `md_block_start`; `kb:space`, `kb:enter`, `kb:numpadEnter` → `md_activate`; `kb:NVDA+k` → `md_link_destination`; `kb:control+alt+leftArrow/rightArrow/upArrow/downArrow/home/end/pageUp/pageDown` → `md_table_previous_column/next_column/previous_row/next_row/first_column/last_column/first_row/last_row`; `kb:NVDA+control+alt+leftArrow/upArrow/rightArrow/downArrow` → `md_table_speak_row/speak_column/say_all_row/say_all_column` (`speak*` = `startAtFirst=True, updateCaret=False`; `say_all*` = `startAtFirst=False, updateCaret=True`, as upstream).
- [ ] **Step 2: Element scripts** (undecorated; generated as today). Each maps to one adapter call: line kinds → `find_line` with the upstream regex (H `RE_HEADING`, digits `getHeadingRegex(n)`, I `RE_LIST_ITEM`, S `RE_SEPARATOR`, X `RE_CHECKBOX`); inline → `find_inline` (K `RE_LINK`, G `RE_IMAGE`, B `RE_BOLD`, E `RE_ITALIC`, D `RE_STRIKETHROUGH`, F `RE_FOOTNOTE`, M `RE_LATEX_MATH`); T/Q/L → `find_block` (`RE_TABLE`, `RE_BLOCKQUOTE`, `RE_LIST_ITEM`); C → `find_code`; comma → `block_boundary`. Common handler `_md_apply(hit)`: line hit → `_set_current_line(hit.line)`, `_report(self._current_line())`; inline hit → set line if changed, `currentCharIndex = hit.char`, `_update_word_index_from_char()`, `_report(hit.text)`; always clear selection. `None` → `_report` the upstream message. Guard: `not self.notes` → `_report(_("No notes"))`. Drop the "Empty note" guard and the old `_md_not_found`.
  Upstream messages (exact, each its own `_()`): `no next heading`/`no previous heading`; `No next heading at level {i}`/`No previous heading at level {i}` (`.format(i=n)`); `no next list item`/`no previous list item`; `no next list`/`no previous list`; `no next table`/`no previous table`; `no next block quote`/`no previous block quote`; `no next code`/`no previous code`; `no next separator`/`no previous separator`; `no next check box`/`no previous check box`; `no next link`/`no previous link`; `no next graphic`/`no previous graphic`; `no next bold`/`no previous bold`; `no next italic`/`no previous italic`; `no next strikethrough`/`no previous strikethrough`; `no next footnote`/`no previous footnote`; `no next math formula`/`no previous math formula`; `Not inside a list, table, or blockquote`.
- [ ] **Step 3: `script_md_activate`.** `link = _mdnav.link_at(...)`; `None` → `gesture.send()`. `#anchor` → `anchor_line(lines, urllib.parse.unquote(dest[1:]))`; found → line hit; not found → `_report(_("No heading found for this link"))`. Else `urlparse(dest)`; `ValueError` → `gesture.send()`; scheme or `os.path.isabs(dest)` → `os.startfile(dest)` (on `OSError`: `log.debugWarning` + `_report(_("Unable to open this link"))`; silent on success); otherwise `gesture.send()`.
- [ ] **Step 4: `script_md_link_destination`.** On a link: repeat count (`scriptHandler.getLastScriptRepeatCount()`) 0 or 1 → `_report(destination)`; ≥2 → nothing. Not on a link: if `globalCommands.commands.script_reportLinkDestination` exists and repeat < 2 → call it with `forceBrowseable=repeat == 1` (fall back to calling with `gesture` only on `TypeError`); else `gesture.send()`.
- [ ] **Step 5: Table scripts.** `table_move` → Hit: set line, char = `hit.char`, `_report(hit.text or _("blank"))`; `"not_in_table"` → `_report(_("Not inside a table"))`; `"edge"` → `_report(_("Edge of table"))`. `table_read` → `_report(", ".join(t or _("blank") for t in cells))`; for `say_all_*` also move to the returned last cell.
- [ ] **Step 6: Trap.** Override `GlobalPlugin.getScript(self, gesture)`: `script = super().getScript(gesture)`; if `script is None and self.markdownNav and getattr(gesture, "isCharacter", False) and config.conf["virtualBuffers"]["trapNonCommandGestures"]` → return `self.script_md_trap` (undecorated; `winsound.MessageBeep()`). Otherwise return `script`.
- [ ] **Step 7: Run** `ruff check . && ruff format --check addon/globalPlugins/invisinote/__init__.py && python -m unittest discover tests` — Expected: clean, all pass.
- [ ] **Step 8: Commit** `git commit -am "Bind Markdown Navigator's full command set; trap other characters"`

---

### Task 4: Docs, translations, build, live check

**Files:**
- Modify: `readme.md` (copy to `addon/doc/en/readme.md` at build), `addon/doc/zh_TW/readme.md`, `buildVars.py` (description), `addon/locale/zh_TW/LC_MESSAGES/nvda.po`

- [ ] **Step 1: English.** Replace the "Markdown navigation" key list with the full table from the spec (all letters, digits, comma, Space/Enter, NVDA+K, table keys and row/column reading); describe the trap (blocks other typed characters with a beep while on, following NVDA's "Trap all non-command gestures from reaching the document" setting, including browse-mode keys on web pages), that table keys say "Not inside a table" outside a Markdown table, and the credit line "Markdown navigation is based on Markdown Navigator by Cary-rowen (GPL)". Remove the old "unmapped keys keep working" sentence. Update any stated minimum NVDA version to 2024.1. Mirror the short NVDA+ALT+Space line in the `buildVars.py` description.
- [ ] **Step 2: zh_TW.** Mirror Step 1 in `addon/doc/zh_TW/readme.md`; use NVDA's own zh_TW name for the trap setting (look it up in `C:/Program Files/NVDA/locale/zh_TW/LC_MESSAGES/nvda.mo`, msgid `Trap all non-command gestures from reaching the document`, with or without `&`). In the po: update the description msgid/msgstr (byte-match), remove msgids no longer used (the old `no next heading level {}` family and any other dropped strings), add zh_TW for every new `_()` string. Verify with the AST check script (every `_()` literal translated except names, description translated).
- [ ] **Step 3: Build** `scons -c && scons` — Expected: package built; `unzip -l` lists `_mnpatterns.py`; manifest `minimumNVDAVersion = 2024.1.0`.
- [ ] **Step 4: Commit** `git add -A readme.md addon/doc/zh_TW buildVars.py addon/locale && git commit -m "Document full Markdown Navigator command set; zh_TW translations"`
- [ ] **Step 5: Live NVDA check** (deploy `__init__.py` as `n.py` with the initTranslation guard plus `_mdnav.py`, `_mnpatterns.py`, `_braille.py`, `_launch.py` to the scratchpad; full restart; installed Invisinote disabled). Hand the user a checklist: each new letter on a test note with every element; comma/Shift+comma; Space on a link opens the browser, Space elsewhere types a space; Enter on `#anchor` jumps; NVDA+K on/off a link; Ctrl+Alt arrows inside a table and "Not inside a table" outside; row/column reading; an unassigned letter beeps (and types once NVDA's trap setting is off); Escape still reaches the app. Report results before claiming done.
