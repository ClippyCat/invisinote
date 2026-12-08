# Markdown navigation parity with Markdown Navigator — design

## Intent
Invisinote's Markdown navigation (NVDA+ALT+Space; spec
`2026-12-08-markdown-quick-nav-design.md`) works well. The user wants every element and
command to **work exactly like the Markdown Navigator add-on** (cary-rowen,
<https://github.com/cary-rowen/markdownNavigator>), which they use in editors, by copying
its logic. Markdown Navigator is GPL-2.0-or-later; Invisinote is GPL v2 — compatible.
Everything still happens in memory, with no window, and only while the mode is on.

## User decisions
- **Scope: all** of Markdown Navigator's browse-mode commands, including Space/Enter link
  activation, comma/Shift+comma block edges, NVDA+K and the Ctrl+Alt table keys.
- **Exact behaviour (option B):** element recognition, what is spoken, and "not found"
  wording match Markdown Navigator, including its quirks. Invisinote's own extras are
  dropped: bare URLs and `[text][ref]` as links, setext headings, front-matter skipping,
  fence-aware heading search, the inline-``` fix, our "no next …" wording.
- **Trap unassigned keys (option A):** while the mode is on, any typed character with no
  Markdown command (letters, digits 7–9 and 0, punctuation — NVDA's `gesture.isCharacter`)
  is blocked with the Windows default beep (`winsound.MessageBeep()`) **when NVDA's
  `config.conf["virtualBuffers"]["trapNonCommandGestures"]` is on** (NVDA default on),
  exactly like Markdown Navigator. When that NVDA setting is off, they type normally.
- **NVDA floor raised to 2024.1 (review answer 1B):** upstream `patterns.py` needs Python
  3.8–3.10 features (walrus, `int | None`, subscripted `collections.abc.Callable`); rather
  than patch the copy, `buildVars.py` `addon_minimumNVDAVersion` becomes `"2024.1.0"`
  (Python 3.11). The copy stays byte-identical to upstream apart from the added header
  comment. Update any doc that states the minimum version.
- **Trap blocks every unassigned character everywhere (review answer 2B):** the trap lives in
  Invisinote's GlobalPlugin `getScript`, which NVDA asks first, so while the mode is on it
  also takes over bare-character commands of browse-mode documents (e.g. N, P, U, R on a
  web page), app modules and other add-ons. Accepted by the user; simple override, no
  lookup of lower layers. Still conditional on NVDA's trap setting (decision above).
- **Table keys always belong to the mode (review answer 3B):** when the position is not in
  a Markdown table, the table keys say "Not inside a table" — they never fall back to
  NVDA's own table navigation or pass through to the app while the mode is on.
- **Empty note (builder's call):** the "Empty note" pre-check is dropped to match upstream
  (a blank note gives e.g. "no next heading"); "No notes" stays for when no note is loaded,
  a state upstream never has.
- **Approach 1:** copy Markdown Navigator's `patterns.py` nearly verbatim and its unit
  tests; rewrite the movement logic of its `navigator.py` as a thin layer over Invisinote's
  in-memory lines.

## Unchanged from the quick-nav spec
NVDA+ALT+Space toggle; mode cue (sounds per "Audio indication of focus and browse modes",
else spoken+brailled words); auto-off on focus move (setting, default on), folder switch,
reload; stays on across note switch; not persisted; Escape never bound or trapped; note
content and messages via `_report` (braille-only aware); selection markers cleared on any
movement; keys bound only while on and removed when off (and on `terminate`).

## Approaches considered
1. **Copy `patterns.py` + tests, adapt `navigator.py` logic over our lines (chosen).** Exact
   rules, upstream fixes can be re-copied. Replaces our own recognition rules and tests.
2. **Tune our `_mdnav.py` to imitate it.** Rejected: drift in the fiddly code-block and
   nested-list logic; not "exact".
3. **Run its navigator unchanged against a fake editor.** Rejected: tied to NVDA editor
   objects and the caret; fragile across both add-ons' updates.

## Source to copy
- Upstream repository at commit `777d3bb8e16f97cd81c372c1ebe99d3ea9724c26` (latest on
  2026-11-27): `addon/globalPlugins/markdownNavigator/patterns.py` and
  `tests/unit/test_block_navigation.py`, `test_link_navigation.py`,
  `test_table_navigation.py`. Builder compares this `patterns.py` with the user's installed
  1.0.2 copy (`%APPDATA%\nvda\addons\markdownNavigator\…`) and notes any difference; the
  pinned commit wins.
- `patterns.py` → `addon/globalPlugins/invisinote/_mnpatterns.py`, kept as close to
  upstream as possible (it imports no NVDA modules, so no changes are expected), with its
  copyright line plus a header naming the source repo, commit and licence.
- Upstream tests → `tests/test_mnpatterns.py` (adapted only for import path / runner).
- Credit in both readmes ("based on Markdown Navigator by Cary-rowen, GPL").

## Behaviour per command (mirrors `navigator.py`; "position" = Invisinote's line + char)
All search from the current position; no wrap. Inline hits set line and char to the match
start, update the word index, and `_report` **only the matched text**. Line hits set the
line (char/word reset) and `_report` the **whole raw line**. Misses `_report` Markdown
Navigator's exact message and keep the position.

| Key (Shift = previous) | Element | Kind (as in `navigator.py`) |
|---|---|---|
| H, 1–6 | heading / level | line regex search (`RE_HEADING`, `getHeadingRegex`) |
| K | link `[text](url)` | inline (`RE_LINK`) |
| G | image | inline (`RE_IMAGE`) |
| B, E, D | bold, italic, strikethrough | inline |
| F | footnote | inline |
| M | math | inline |
| S | separator | line search |
| X | checkbox | line search |
| I | list item | per `navigator.py` |
| L | list (incl. nested) | `getListBlockStarts` |
| T, Q | table, block quote | block navigation (skip current block; back to block start) |
| C | code block or inline code | `_navigateCodeFast` logic |
| , / Shift+, | after / start of current list, table or quote | `getBlockBoundary`; "Not inside a list, table, or blockquote" |

- **Space, Enter, numpad Enter:** if the position is inside a `[text](url)` link
  (`getMarkdownLinkAtOffset` at the char index): `#anchor` → jump to the heading with that
  `{#anchor}` (`findHeadingAnchor`), report the line, or "No heading found for this link";
  an `http`/`https` URL → `os.startfile`, "Unable to open this link" on failure (silent on
  success; focus moving to the browser then auto-offs if the setting is on). **Deviation
  from upstream (user decision after review):** other schemes, file paths and absolute paths
  are never opened, so a note link can't launch a program. Anything else, or not on a link →
  `getScript` returns no script, so NVDA keeps looking (browse mode, the app) and the key
  behaves normally (review fix: `gesture.send()` from a GlobalPlugin skipped those layers).
  NVDA+K off a link is likewise left to NVDA's own command.
- **NVDA+K:** on a link → report its destination; pressed twice → Markdown Navigator shows
  it in a browseable window (`ui.browseableMessage`). **Invisinote never opens windows**,
  so pressed twice reports the destination again via `_report` (builder's call — flag at
  review). Not on a link → NVDA's own `globalCommands.commands.script_reportLinkDestination`
  if it exists in the running NVDA, else `gesture.send()`.
- **Table keys** (Ctrl+Alt+arrows/Home/End/PageUp/PageDown move by cell; NVDA+Ctrl+Alt+
  Left/Up read row/column; NVDA+Ctrl+Alt+Right/Down read from the cell to the end of the
  row/column), using `getTableContext` / `getTableCellForMovement` / `parseTableRow`. Moving
  sets the char index to the cell's content start and reports the cell text ("blank" if
  empty). "Not inside a table" (always when the position is not in a Markdown table; no
  native fallback) / "Edge of table" as upstream. **Forced difference:** row and
  column reading is one `_report` of the cell texts joined with ", " (empty cells "blank"),
  because NVDA's table say-all needs a real text control. The four reading commands do not
  move the position except where upstream's say-all would (`sayAllRow`/`sayAllColumn` move
  to the last cell read — builder matches upstream's `updateCaret` flags).
- **Trap:** a GlobalPlugin `getScript` override returns a beep script for any
  `gesture.isCharacter` gesture with no Markdown script while the mode is on and NVDA's
  trap setting is on. Gestures with NVDA/Ctrl/Alt modifiers are not characters and are
  never trapped (all NVDA+ALT commands keep working).

## Structure
- `_mnpatterns.py` (copied), `_mdnav.py` rewritten as the adapter: pure functions over
  `lines: list[str]` (keepends) returning targets (line, char, text-to-report or message
  key), so the movement logic stays unit-testable without NVDA. Our old `tests/test_mdnav.py`
  is replaced by tests of the adapter's movement behaviour, written from `navigator.py`.
- `__init__.py`: new gesture table and scripts, Space/Enter/NVDA+K/table handlers, trap.
- All new user-visible strings wrapped in `_()` using Markdown Navigator's English wording,
  with zh_TW translations (Markdown Navigator ships zh_CN, not zh_TW — translate ourselves;
  its zh_CN catalog may be used as a reference).

## Docs / translation
Readmes (root `readme.md` → `addon/doc/en`, and zh_TW) and the `buildVars.py`
description (byte-matched in the zh_TW po): full key table, Space/Enter/NVDA+K, table keys,
the trap behaviour and its NVDA setting, the credit line.

## Builder's calls
- Branch `markdown-navigator-parity` from `markdown-quick-nav` (unmerged).
- Exact adapter API, file split, and test cases beyond the upstream tests.
- NVDA+K pressed twice behaviour (above).
- Version bump deferred to release.
- Live NVDA verification via the scratchpad rig before claiming done.
