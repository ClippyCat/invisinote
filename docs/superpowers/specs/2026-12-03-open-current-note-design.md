# Open current note (NVDA+ALT+F) — design

## Intent
Let the user jump from virtually browsing a note to editing it: NVDA+ALT+F opens
the note currently being read as a real file in its default Windows app.

## Approaches
- **"edit" shell verb, falling back to the default action (chosen, revised after review).**
  `os.startfile(path, "edit")`, then `os.startfile(path)` on OSError. Script types
  (.bat/.vbs/.js/.py) open in their editor instead of running; .txt has no edit verb
  so it opens in the default app, same as pressing Enter in File Explorer.
- Default action only — rejected after review: runs script-type notes silently.
- Always Notepad — rejected: ignores the user's own file associations (e.g. `.md`).
- Configurable editor setting — rejected: extra settings UI for no stated need.

## Behaviour
- Gesture `kb:NVDA+ALT+F` → `script_open_note`, description "Open current note".
- Success: `_launch.open_for_editing(path)`; Invisinote says **nothing** (user decision, option A)
  — the app's own window-title announcement confirms it and avoids double speech.
- No notes loaded / empty folder: says "No note to open"; focus stays put.
- `OSError` (file gone): says "Could not open note"; logged at debugWarning (no error tone).
- No associated app: Windows shows its "How do you want to open this file?" dialog.
- Opens at the top of the file (no line positioning — not possible generically).
- No auto-reload: edits appear in Invisinote after NVDA+ALT+N.

## Docs / translation
- Listed right after NVDA+ALT+P in `readme.md`, `addon/doc/zh_TW/readme.md`, and
  `buildVars.py` `addon_description`; zh_TW `.po` msgid updated byte-for-byte with
  buildVars, plus translations for the three new strings.

## Non-goals
Jumping to the current line, choosing an editor, watching the file for changes.
