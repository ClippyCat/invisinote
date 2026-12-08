# Markdown quick navigation (replaces the rendered view) — design

## Intent
NVDA+ALT+Space currently renders the note to HTML and opens it in an NVDA browse-mode
window (moved off-screen, but still a real window). The user does not want a window
opened. Instead, NVDA+ALT+Space toggles a **Markdown navigation mode**: while it is on,
single-letter keys jump through the current note's raw Markdown using Invisinote's own
in-memory position, the way the Markdown Navigator add-on (cary-rowen) does inside an
editor. Focus never moves; no window is created.

Side benefit: all output goes through `_report`, so braille-only mode now covers it
(the rendered view was spoken by NVDA itself and was a documented braille-only gap).

## Goals
- No window, ever, for Markdown browsing.
- Fast element jumps (heading, link, list, table, …) over the current note.
- Hear exactly what is in the file.

## Non-goals
- Rendering or translating Markdown ("heading level 2, …") — rejected by the user.
- Elements list (NVDA+F7 equivalent), say-all, table cell navigation, images, bold/italic.
- Arrow-key reading inside the mode — existing NVDA+ALT line/word/char commands remain the
  way to read.

## Anti-goals
- Swallowing typing the user meant for another app. Keys are captured only while the mode
  is on, and only the mapped keys.
- Capturing Escape. Escape always reaches the focused app (closing dialogs, leaving calls).

## User decisions
- **NVDA+ALT+Space** toggles the mode (replaces "Render note as markdown").
- **Auto-off is a setting.** New checkbox **"Turn off Markdown navigation when focus moves"**,
  placed after "Braille only", before "Cycle encodings". **Checked by default.**
  - Checked: the mode turns off when focus moves to another window or control.
  - Unchecked: the mode stays on until NVDA+ALT+Space is pressed again. Escape does
    **not** turn it off.
- **Raw lines** are announced (option A), not translated.
- **Links** (option B): announce only the link's raw text, put the character position at
  its first character; K again goes to the next link on the same line if there is one.
- **Detection approach: own line-by-line pattern matching** in a new pure module (option 1).
- **Search start is exclusive, even right after a note loads** (option A at review): a note
  load puts the position on the first line unread, and H/K/etc. search from the line after
  it (K: from after the current character). An element on the first line is reached by
  moving past it and pressing Shift+key. Consistent with NVDA+ALT+K, which also moves to
  the second line without reading the first.

## Approaches considered
1. **Own line-by-line pattern matching (chosen).** Notes are already in memory as lines;
   a small pattern set classifies lines, tracking fenced code blocks. Pure, unit-testable
   without NVDA. Lets us delete the vendored Python-Markdown library and `_window.py`.
   Trade-off: can miss very unusual Markdown.
2. **Reuse vendored Python-Markdown's parser.** Exact Markdown semantics, but it emits HTML
   with no source line numbers, so mapping back to note lines is fragile; keeps the big
   vendored library. Rejected.
3. (Mode-lifetime variants: one-key command layer rejected as too many keystrokes for
   browsing; "stays on" and "auto-off on focus" both kept, selected by the setting.)

## Behaviour

### Toggle (NVDA+ALT+Space, script description "Toggle Markdown navigation")
- No note loaded (`self.notes` empty): report "No note loaded" via `_report`,
  mode stays off. (Turning **off** always works.)
- **Mode cue** (one helper, used for every on/off below — user decision, option B): if NVDA's
  `config.conf["virtualBuffers"]["passThroughAudioIndication"]` ("Audio indication of focus
  and browse modes") is on, play NVDA's `waves/browseMode.wav` for on and
  `waves/focusMode.wav` for off (`nvwave.playWaveFile(os.path.join(globalVars.appDir,
  "waves", ...))`), with no message. If that setting is off, `ui.message("Markdown
  navigation on")` / `"Markdown navigation off"` — mode names, spoken **and** brailled even
  in braille-only (same rule as the braille-only toggle). Same behaviour as Markdown
  Navigator and NVDA's own browse mode.
- Mode state is **not persisted**: NVDA always starts with it off.

### Auto-off on focus move (when the setting is checked)
- Implemented with `GlobalPlugin.event_gainFocus`. Call `nextHandler()` **first**, then
  turn the mode off and give the off cue, so a spoken off message comes after (not cut off
  by) the new focus announcement.
- Remember the focus object at the moment the mode turned on; a gainFocus for **the same
  object** (some apps, e.g. Teams, re-fire focus on the same control) does not turn it off.
- Unchecking the setting while the mode is on simply stops auto-off from then on.

### Keys while the mode is on (Shift = previous)
| Key | Jumps to |
|---|---|
| H / Shift+H | heading (any level) |
| 1–6 / Shift+1–6 | heading of that level |
| K / Shift+K | link |
| I / Shift+I | list item |
| L / Shift+L | list (first item of a list) |
| T / Shift+T | table (first line of a table) |
| Q / Shift+Q | block quote (first line of the quote) |
| C / Shift+C | fenced code block (opening fence line) |

- Bound with `self.bindGesture(...)` when the mode turns on and removed with
  `self.removeGestureBinding(...)` when it turns off (verify against NVDA 2019.3's
  `baseObject.ScriptableObject`; fall back to a `getScript` override if absent). The
  letter scripts have **no** `@script` description so they don't appear in Input Gestures
  as permanent global bindings; the toggle does.
- Unmapped keys pass through normally. All NVDA+ALT commands keep working in the mode.
- WCAG 2.1.4 Character Key Shortcuts is met: single-key shortcuts exist only while the
  user has turned the mode on, and the user can turn it off.
- **Changing note** (NVDA+ALT+U/O) keeps the mode on; jumps act on the new note.
- **Changing folder** (NVDA+ALT+[ / ]) turns the mode off (user decision: the new folder may
  have no note). Only when a switch actually happens and the mode was on: first the off
  cue, then the usual
  folder report via `_report`, so in braille-only the folder text is what stays held on
  the display. "No previous/next folder" leaves the mode as it was.
- **Reloading notes** (NVDA+ALT+N) always turns the mode off, the same way (user decision):
  the off cue first if it was on, then the reload result via `_report`.

### Block jumps (H, 1–6, I, L, T, Q, C)
- Search from the line after (or before) the current line; no wrap.
- On a hit: `_set_current_line(index)` (char and word reset to 0), clear selection
  anchors (non-selection movement rule), and `_report` the whole raw line (newline
  stripped), exactly as NVDA+ALT+K would read it.
- For multi-line blocks (list, table, quote, code), the target is the **first line** of the
  block; jumping forward from inside a block goes to the next block, not the next line of
  the same block. Jumping backward from inside a block goes to that block's first line
  first (matches Markdown Navigator).
- No hit: `_report("no next heading")` / `"no previous heading"` etc.; position unchanged.
  Heading-level keys say e.g. "no next heading level 2".
- Note empty (all blank): report "Empty note".

### Link jumps (K)
- Forward: the first link on the current line starting after `currentCharIndex`, else the
  first link on following lines. Backward: mirror (last link starting before the char
  index, else last link on preceding lines).
- On a hit: set line (if changed) and `currentCharIndex` to the link start, update the
  word index from the char (`_update_word_index_from_char`), clear selection anchors, and
  `_report` the link's raw text, e.g. `[NVDA site](https://nvaccess.org)`.

### What counts as each element (outside fenced code blocks)
- **Fenced code block:** a line starting (≤3 spaces) with ``` or ~~~ opens a block; it
  closes at a fence of the same character and at least the same length. Lines inside are
  not headings/lists/links/etc. An unclosed fence runs to the end of the note.
- **ATX heading:** ≤3 spaces, 1–6 `#`, then space or end of line. Level = count of `#`.
- **Setext heading:** a non-blank, non-list, non-quote line directly followed by a line of
  only `=` (level 1) or only `-` (level 2) (≤3 leading spaces, trailing spaces allowed).
  The target is the **title line**. A `---` after a blank line is a horizontal rule, not a
  heading.
- **List item:** optional indentation, then `-`, `*`, `+`, or digits followed by `.` or `)`,
  then a space. A `---`/`***` horizontal rule is not a list item.
- **List:** a list item whose previous non-blank line is not a list item and not an
  indented continuation of one. (Blank lines between items do not start a new list.)
- **Table:** a line containing `|` immediately followed by a delimiter row
  (`|`, `-`, `:`, spaces only, at least one `-`). The table is that header line plus
  following lines containing `|`.
- **Block quote:** ≤3 spaces then `>`. A quote block is consecutive quote lines.
- **Link:** inline `[text](url)`, reference `[text][ref]`, autolink `<https://…>`, and
  **bare URLs** (`http://`, `https://`, `www.`) — plain-text notes often have them
  (builder's call, flag at review). Images `![alt](src)` are **not** links. Links inside
  inline code spans `` `…` `` are ignored.

## Removal
- Delete `script_render_markdown`, `_render_markdown`, `_hide_render_window`, the
  `_RENDER_*` constants, the `_VENDOR_DIR` sys.path insertion, `_window.py`,
  `addon/globalPlugins/invisinote/_vendor/`, and `tests/test_window_select.py`.
- Drop now-unused strings ("Render note as markdown", "Markdown rendering unavailable")
  from the zh_TW po.

## Structure
- New pure module `addon/globalPlugins/invisinote/_mdnav.py` (stdlib only, no NVDA
  imports): classifies lines given the note's line list, and offers
  `find_block(lines, start_index, direction, kind, level=None) -> index | None` and
  `find_link(lines, line_index, char_index, direction) -> (line, char, text) | None`.
  Unit tests in `tests/test_mdnav.py` in the same style as the existing tests.
- `__init__.py`: toggle script, focus handler, gesture bind/unbind, letter scripts calling
  `_mdnav`, new setting persisted as `markdown_nav_auto_off.txt` (`"1"`/`"0"`, default
  `"1"` when the file is missing), `apply_settings` gains the parameter.

## Docs / translation
- Update the NVDA+ALT+Space entry and add a "Markdown navigation" key table + the setting
  in `addon/doc/en/readme.md`, `addon/doc/zh_TW/readme.md`, and the `buildVars.py`
  description (zh_TW po msgid must byte-match it — see the gettext gotchas).
- Remove the readme note that the rendered view is not covered by braille-only.
- zh_TW translations for all new strings; `scons -c && scons` after po edits.

## Builder's calls
- Branch: build on top of the unmerged `braille-only` branch (needs `_report`'s
  braille-only path); new branch `markdown-quick-nav` from it.
- Version bump deferred to release time (release checklist).
- Exact regexes, helper names, and test cases beyond the rules above.
- Same-focus check compares NVDAObjects with `==` (NVDA's object equality), not `is`.
- Reference definition lines (`[ref]: url`) are not links; the `[text][ref]` usage is.
- Number keys bind the main-row digits only, not the numpad (numpad digits are NVDA review
  keys in laptop/desktop layouts).
- A zero-byte or all-blank note: the toggle still turns on (a note is loaded); jumps report
  "Empty note".
- Live NVDA verification via the scratchpad rig before claiming done.
