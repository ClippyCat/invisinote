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

NVDA+ALT+Space turns Markdown navigation on. While it is on, single keys jump
through the current note's Markdown, wherever you are working. The commands and
what they recognise work exactly like the Markdown Navigator add-on. Add Shift to a
letter or number to go back instead of forward.

* H: next heading
* 1 to 6: next heading at that level
* I: next list item
* L: next list, including nested lists
* T: next table
* Q: next block quote
* C: next code block or inline code
* S: next separator (`---`, `***`)
* X: next checkbox (`- [ ]`, `- [x]`)
* K: next link (`[text](url)`)
* G: next image
* B: next bold text
* E: next italic text
* D: next strikethrough text
* F: next footnote
* M: next math expression
* Comma: the line after the current list, table or block quote; Shift+comma: its
  first line
* Space or Enter on a link: follow it. A link to a heading anchor (`#name`) jumps to
  that heading; a web address (`http` or `https`) opens in your browser. For safety,
  links to files, programs or anything else are never opened, unlike Markdown
  Navigator. Elsewhere, Space and Enter work normally.
* NVDA+K: report where the link at your position points. Off a link, NVDA's own
  command runs.

Inside a Markdown table:

* Ctrl+Alt+Left or Right Arrow: previous or next cell in the row
* Ctrl+Alt+Up or Down Arrow: cell above or below
* Ctrl+Alt+Home or End: first or last cell in the row
* Ctrl+Alt+Page Up or Page Down: first or last cell in the column
* NVDA+Ctrl+Alt+Left Arrow: read the current row
* NVDA+Ctrl+Alt+Up Arrow: read the current column
* NVDA+Ctrl+Alt+Right Arrow: read from the current cell to the end of the row
* NVDA+Ctrl+Alt+Down Arrow: read from the current cell to the end of the column

Outside a Markdown table these keys say "Not inside a table" while the mode is on.

For headings, lists, tables and the other whole-line elements you hear the line
exactly as it is written, for example `## Setup steps`. For links, bold text and
the other inline elements you hear only the element itself. At the end of the note
you hear, for example, "no next heading", and your position stays where it was.
Jumps start after your current position, so to reach an element on the first line
of a note, move past it and press Shift with its key.

While the mode is on, any other typed character is blocked with a beep instead of
reaching the app you are in, as long as NVDA's "Trap all non-command gestures from
reaching the document" setting (Browse Mode settings) is on. That includes keys
other add-ons or browse mode use on web pages. Escape and all NVDA+ALT commands
always keep working.

Markdown navigation stays on when you move to another note. It turns off when you
press NVDA+ALT+Space again, move to another folder, or load the notes again
(NVDA+ALT+N), and, if the setting below is checked, when focus moves to another
window or control. If NVDA's "Audio indication of focus and browse modes" setting
is on, you hear NVDA's browse mode sound when it turns on and its focus mode sound
when it turns off; otherwise NVDA says "Markdown navigation on" or "Markdown
navigation off".

Markdown navigation is based on the
[Markdown Navigator](https://github.com/cary-rowen/markdownNavigator) add-on by
Cary-rowen, licensed under the GNU GPL.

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
