# Open current note (NVDA+ALT+F) — design

## Intent
Let the user jump from virtually browsing a note to editing it: NVDA+ALT+F opens
the note currently being read as a real file in its default Windows app.

## Approaches
- **Default associated app via `os.startfile` (chosen).** Same as pressing Enter
  on the file in File Explorer; mirrors NVDA+ALT+P (open folder in Explorer).
- Always Notepad — rejected: ignores the user's own file associations (e.g. `.md`).
- Configurable editor setting — rejected: extra settings UI for no stated need.

## Behaviour
- Gesture `kb:NVDA+ALT+F` → `script_open_note`, description "Open current note".
- Success: `os.startfile(path)`; Invisinote says **nothing** (user decision, option A)
  — the app's own window-title announcement confirms it and avoids double speech.
- No notes loaded / empty folder: says "No note to open"; focus stays put.
- `OSError` (no associated app, file gone): says "Could not open note"; logged.
- Opens at the top of the file (no line positioning — not possible generically).
- No auto-reload: edits appear in Invisinote after NVDA+ALT+N.

## Docs / translation
- Listed right after NVDA+ALT+P in `readme.md`, `addon/doc/zh_TW/readme.md`, and
  `buildVars.py` `addon_description`; zh_TW `.po` msgid updated byte-for-byte with
  buildVars, plus translations for the three new strings.

## Non-goals
Jumping to the current line, choosing an editor, watching the file for changes.
