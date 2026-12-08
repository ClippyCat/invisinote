# Invisinote

Invisinote is an NVDA add-on for reading plain-text notes without leaving the
application you are working in. No window opens and focus never moves: the notes
are loaded into memory and you browse them entirely with keyboard gestures,
while the app you are in keeps the focus.

## Getting started

1. Open NVDA's Settings dialog and choose the **Invisinote**
   category.
2. Add one or more folders that contain your notes, and the file extensions to
   read (`txt` by default).
3. Press NVDA+ALT+N to load the notes in the current folder. NVDA announces how
   many notes were found.
4. Move between notes with NVDA+ALT+U and NVDA+ALT+O, then read line by line,
   word by word, or character by character with the gestures below.

Notes are read in sorted filename order. Loading again (NVDA+ALT+N) picks up
files you have added or changed since.

## Gestures

### Folders and notes

* NVDA+ALT+P: open the current folder in File Explorer
* NVDA+ALT+F: open the current note in its default app
* NVDA+ALT+\[: previous folder
* NVDA+ALT+]: next folder
* NVDA+ALT+N: load the notes in the current folder
* NVDA+ALT+U: previous note
* NVDA+ALT+O: next note

### Reading

* NVDA+ALT+SHIFT+A: read the whole note
* NVDA+ALT+I: previous line
* NVDA+ALT+K: next line
* NVDA+ALT+J: previous word
* NVDA+ALT+L: next word
* NVDA+ALT+,: previous character
* NVDA+ALT+.: next character
* NVDA+ALT+H: start of line
* NVDA+ALT+': end of line
* NVDA+ALT+Space: turn Markdown navigation on or off (see below)

### Markdown navigation

NVDA+ALT+Space turns Markdown navigation on. While it is on, single letters jump
through the current note's Markdown, wherever you are working. Add Shift to go
back instead of forward. While it is on, the letters and numbers below, with or
without Shift, jump instead of typing in the app you are in.

* H: next heading
* 1 to 6: next heading at that level
* K: next link
* I: next list item
* L: next list
* T: next table
* Q: next block quote
* C: next code block

You hear the line exactly as it is written in the note, for example
`## Setup steps`. For a link, you hear only the link itself, and pressing K again
moves to the next link on the same line. At the end of the note you hear, for
example, "no next heading", and your position stays where it was. Other keys,
including Escape, keep working normally in the app you are in, and all the
NVDA+ALT commands keep working too. Jumps start from the line after your current
position, so to reach an element on the first line of a note, move past it and
press Shift with its letter.

Markdown navigation stays on when you move to another note. It turns off when you
press NVDA+ALT+Space again, move to another folder, or load the notes again
(NVDA+ALT+N), and, if the setting below is checked, when focus moves to another
window or control. If NVDA's "Audio indication of focus and browse modes" setting
is on, you hear NVDA's browse mode sound when it turns on and its focus mode sound
when it turns off; otherwise NVDA says "Markdown navigation on" or "Markdown
navigation off".

### Copying

* NVDA+ALT+A: copy the whole note
* NVDA+ALT+;: copy the current line
* NVDA+ALT+F9: set the selection start at the current position
* NVDA+ALT+F10: set the selection end; press twice to copy the selection
* NVDA+ALT+BACKSPACE: clear the selection markers

### Encoding

* NVDA+ALT+E: switch to the next note encoding
* NVDA+ALT+SHIFT+E: switch to the previous note encoding
* NVDA+ALT+B: switch between speech and braille output and braille-only output

Moving to another note resets the line, word and character position. Moving
between lines resets the word and character position. Any movement that is not a
selection command clears the selection markers.

## Settings

Settings live in NVDA's Settings dialog under the **Invisinote**
category. An **Open Invisinote settings** command that jumps straight to that
category is available in NVDA's Input Gestures dialog, under the invisinote
category, if you would like to assign a shortcut of your own.

* **Folders** — the folders Invisinote reads notes from. Move between them with
  NVDA+ALT+\[ and NVDA+ALT+].
* **File types** — the extensions treated as notes, for example `txt` or `md`.
* **Braille only** — show everything Invisinote says on your braille display only,
  never spoken, so note content stays out of screen shares and recordings. Messages
  stay on the display until your next action. Also toggled with NVDA+ALT+B.
  In braille-only mode, the title of an app opened with NVDA+ALT+F is still spoken by
  NVDA.
* **Turn off Markdown navigation when focus moves** — checked by default. When
  checked, Markdown navigation turns off as soon as focus moves to another window
  or control. When unchecked, it stays on until you press NVDA+ALT+Space again.
* **Cycle encodings** — the encodings NVDA+ALT+E and NVDA+ALT+SHIFT+E step
  through. Uncheck the ones you never use so cycling stays short. If the active
  encoding is unchecked, Invisinote falls back to the first one still enabled.

Available encodings are UTF-8, UTF-8 with BOM, Big5 (Traditional Chinese),
GB18030 (Simplified Chinese), Windows-1252 and Latin-1. If a note cannot be
decoded with the active encoding, it is re-read as Latin-1 so that reading never
fails outright.

## About this project

Invisinote is an open-source NVDA add-on, licensed under the GNU GPL v2.

* Repository: <https://github.com/ClippyCat/invisinote>
* Author: ClippyCat
* Issues and feature requests: <https://github.com/ClippyCat/invisinote/issues>

The add-on is built with SCons; see `CLAUDE.md` in the repository for build and
development notes. Contributions and translations are welcome — new languages go
in `addon/locale/<lang>/LC_MESSAGES/nvda.po`.
