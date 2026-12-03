"""Open a note file for editing via the Windows shell. Stdlib only, so it is unit-testable."""

import os


def open_for_editing(path, startfile=None):
	"""Open ``path`` with its "edit" shell verb, else its default action.

	Script types (.bat, .vbs, ...) register "edit" (Notepad); their default action would
	run them. Types without an "edit" verb (e.g. .txt) fall back to the default action.
	Raises OSError if both attempts fail (missing file, no association).
	"""
	if startfile is None:
		startfile = os.startfile
	try:
		startfile(path, "edit")
	except OSError:
		startfile(path)
