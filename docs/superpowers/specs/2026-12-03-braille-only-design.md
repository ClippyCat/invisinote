# Braille-only output — design

## Intent
During Zoom/Teams screen shares (computer sound shared) and OBS recordings, the user
reads notes with Invisinote and must not have note content spoken into the share.
A braille-only mode sends every Invisinote message to the braille display and none
to speech. (A private second voice on USB-C earbuds is a separate, later feature.)

## Decisions (user's)
- Toggle by gesture **NVDA+ALT+B** ("Toggle braille only") **and** a settings checkbox
  **"Braille only"**, placed after File types, before Cycle encodings. Both stay in sync;
  persisted in `braille_only.txt` in the config folder.
- Toggle feedback: switching **to** braille only → "Braille only" shown in braille, not
  spoken. Switching **back** → "Speech and braille" spoken and brailled (normal path).
- In braille-only mode **all** Invisinote messages (incl. errors) go to braille only.
- Messages stay on the display **until the next action** — ignore NVDA's message timeout
  and its "Show messages: Disabled" for Invisinote's own messages only. NVDA's
  config is never written.

## Approaches
- **Single `_report(text)` helper replacing all `ui.message` calls (chosen).**
- Monkeypatch `ui.message` globally — rejected: mutes other add-ons.
- Toggle NVDA speech mode around messages — rejected: risks muting NVDA the share needs.

## How "until next action" works (from NVDA source, 2019.3 and 2026.1)
`braille.handler.message()` returns early when messages are disabled
(`showMessages == DISABLED` in new NVDA; `messageTimeout == 0` in 2019.3), and calls
`handler._resetMessageTimer()` both on display and **whenever the user pans** — so a
one-shot config override would still time out after panning. Instead:
- Invisinote shows its message itself, replicating `message()`'s body (clear/reuse
  `handler.messageBuffer`, append a `braille.TextRegion(text)`, `region.update()`,
  `buffer.update()`, `handler.buffer = messageBuffer`, `handler.update()`), stopping any
  pending `handler._messageCallLater`, and remembering the region object.
- It wraps `handler._resetMessageTimer` on the instance: if the message buffer's first
  region **is** Invisinote's remembered region, stop any timer and return; otherwise call
  the original. Ownership by identity means NVDA's own messages keep normal timeouts.
- The wrapper is installed on the first braille-only message (via `MessageHold`) and removed in `terminate`.
- Normal dismissal still works: a key press / focus change replaces the buffer. The shown
  message records `handler._keyCountForLastMessage = keyboardHandler.keyCounter` like
  `message()` does; without it NVDA dismisses the held text on any app update (review fix).
- Empty text (blank note line) is shown as an empty line, like `message("")` (review fix).
- NVDA+CTRL+R re-creates `braille.handler` without reloading plugins, so `MessageHold`
  re-installs the wrapper on whichever handler a message is shown on (review fix).
- "Display speech" braille mode (NVDA 2024.2+, `braille.mode == "speechOutput"`): NVDA draws
  `mainBuffer`, so the text goes there instead of the message buffer, no hold (review fix).

## Not covered (documented in readme)
NVDA+ALT+Space's rendered view is read by NVDA itself; NVDA+ALT+F's opened app title is
spoken by NVDA.

## Docs / translation
Gesture + limitation in `readme.md`, `addon/doc/zh_TW/readme.md`, `buildVars.py`
description (byte-matched in the zh_TW po), plus zh_TW translations of new strings.
