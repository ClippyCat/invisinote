# Markdown navigation for Invisinote, ported from Markdown Navigator.
# Copyright (C) 2026 Cary-rowen <manchen_0528@outlook.com> (original navigator.py logic, GPL-2.0-or-later).
# Ported onto Invisinote's in-memory note lines: each function mirrors the named method of
# Markdown Navigator's navigator.py at commit 777d3bb8e16f97cd81c372c1ebe99d3ea9724c26, with
# FastDocumentManager replaced by a list of lines and a line index. Pure: no NVDA imports.

from collections import namedtuple
from urllib.parse import urlparse

try:
	# Inside NVDA this module lives in the add-on's plugin package.
	from . import _mnpatterns as patterns
except ImportError:
	# Unit tests import it as a top-level module.
	import _mnpatterns as patterns

# A navigation target. `char is None` is a line hit: the caller moves to the start of `line`
# and reads the whole line. Otherwise the caller moves to `char` on `line` and reads `text`.
Hit = namedtuple("Hit", "line char text")


def _getter(lines):
	def getText(index):
		return lines[index] if 0 <= index < len(lines) else ""

	return getText


def _line_hit(lines, index):
	return Hit(index, None, lines[index])


def find_line(lines, line, direction, regex):
	"""_navigateFast with focus_element=False: the next/previous line where regex.search matches."""
	index = line + direction
	while 0 <= index < len(lines):
		if regex.search(lines[index]):
			return _line_hit(lines, index)
		index += direction
	return None


def find_inline(lines, line, char, direction, regex):
	"""_navigateFast with focus_element=True: the next/previous match, starting on the current line."""
	getText = _getter(lines)
	matches = list(regex.finditer(getText(line)))
	if direction == 1:
		target = next((m for m in matches if m.start() > char), None)
	else:
		target = next((m for m in reversed(matches) if m.start() < char), None)
	if target:
		return Hit(line, target.start(), target.group())
	index = line + direction
	while 0 <= index < len(lines):
		matches = list(regex.finditer(lines[index]))
		if matches:
			m = matches[0] if direction == 1 else matches[-1]
			return Hit(index, m.start(), m.group())
		index += direction
	return None


def find_block(lines, line, direction, regex):
	"""_navigateBlockFast: tables, block quotes, and lists (via getListBlockStarts)."""
	getText = _getter(lines)
	n = len(lines)
	if regex is patterns.RE_LIST_ITEM:
		starts = patterns.getListBlockStarts(getText, n)
		if direction == 1:
			target = next((i for i in starts if i > line), None)
		else:
			target = next((i for i in reversed(starts) if i < line), None)
		return None if target is None else _line_hit(lines, target)

	def isMatch(index):
		return bool(regex.match(getText(index)))

	in_block = isMatch(line)
	# When navigating backward while inside a block, first locate block start.
	if direction == -1 and in_block:
		if line - 1 >= 0 and isMatch(line - 1):
			start = line
			while start > 0 and isMatch(start - 1):
				start -= 1
			return _line_hit(lines, start)

	index = line + direction
	while 0 <= index < n:
		is_match = isMatch(index)
		if in_block:
			if not is_match:
				in_block = False
		elif is_match:
			target = index
			if direction == -1:
				while target > 0 and isMatch(target - 1):
					target -= 1
			return _line_hit(lines, target)
		index += direction
	return None


def find_code(lines, line, char, direction):
	"""_navigateCodeFast: fenced code block boundaries and inline code."""
	getText = _getter(lines)
	current = getText(line)
	should_skip_block = False
	if patterns.RE_CODE_BLOCK.match(current):
		has_info = len(current.strip()) > 3
		if direction == 1:
			should_skip_block = True
		else:
			# Don't skip upwards from a start tag; from an end tag, skip up to the start.
			should_skip_block = not has_info
	else:
		caret = max(char, 0)
		matches = list(patterns.RE_INLINE_CODE.finditer(current))
		if direction == 1:
			target = next((m for m in matches if m.start() > caret), None)
		else:
			target = next((m for m in reversed(matches) if m.start() < caret), None)
		if target:
			return Hit(line, target.start(), target.group())

	index = line + direction
	while 0 <= index < len(lines):
		text = lines[index]
		if patterns.RE_CODE_BLOCK.match(text):
			if direction == -1 and len(text.strip()) <= 3:
				# Found an end tag: look back for its start tag, else stop here.
				scan = index
				while scan > 0:
					scan -= 1
					previous = lines[scan]
					if patterns.RE_CODE_BLOCK.match(previous) and len(previous.strip()) > 3:
						index = scan
						break
			return _line_hit(lines, index)
		if not should_skip_block:
			matches = list(patterns.RE_INLINE_CODE.finditer(text))
			if matches:
				m = matches[0] if direction == 1 else matches[-1]
				return Hit(index, m.start(), m.group())
		index += direction
	return None


def block_boundary(lines, line, direction):
	"""_find_block_boundary: the line after (1) or the start of (-1) the current list, table or quote.
	A target past the last line lands at the end of the note's text."""
	n = len(lines)
	target = patterns.getBlockBoundary(_getter(lines), n, line, direction)
	if target is None or n == 0:
		return None
	if target >= n:
		last = lines[n - 1]
		return Hit(n - 1, len(last.rstrip("\r\n")), last)
	return _line_hit(lines, target)


def link_at(lines, line, char):
	"""(start, end, destination, label) of the inline link containing `char`, or None."""
	if not 0 <= line < len(lines):
		return None
	return patterns.getMarkdownLinkAtOffset(lines[line], char)


def link_action(lines, line, char):
	"""What Space/Enter do at the position, adapted from script_activateMarkdownLink:
	("anchor", destination) for "#name", ("open", destination) for an http or https address,
	or None (anything else): the key is left to NVDA and the app."""
	link = link_at(lines, line, char)
	if link is None:
		return None
	destination = link[2]
	if destination.startswith("#"):
		return ("anchor", destination)
	try:
		parsed = urlparse(destination)
	except ValueError:
		return None
	# Invisinote deviation (user decision): only web addresses open, so a note can never launch a
	# program or file; Markdown Navigator also opens any scheme and absolute paths.
	if parsed.scheme.lower() in ("http", "https"):
		return ("open", destination)
	return None


def anchor_line(lines, anchor):
	"""Line of the heading carrying an explicit {#anchor}, or None."""
	return patterns.findHeadingAnchor(_getter(lines), len(lines), anchor)


def table_move(lines, line, char, row_offset=0, column_offset=0, to_edge=False):
	"""_navigateTableFast: Hit at the target cell's content, or "not_in_table" / "edge"."""
	context = patterns.getTableContext(_getter(lines), len(lines), line, char)
	if context is None:
		return "not_in_table"
	target = patterns.getTableCellForMovement(context, row_offset, column_offset, to_edge)
	if target is None:
		return "edge"
	row_line, cell = target
	return Hit(row_line, cell["content_start"], cell["text"])


def table_read(lines, line, char, axis, start_at_first):
	"""_markdownTableSayAll's cell selection: (cell texts, (line, char) of the last cell) or
	"not_in_table"."""
	context = patterns.getTableContext(_getter(lines), len(lines), line, char)
	if context is None:
		return "not_in_table"
	rows, current_row, current_column = context
	if axis == "row":
		row_line, cells = rows[current_row]
		start_column = 0 if start_at_first else current_column
		selected = [(row_line, cell) for cell in cells[start_column:]]
	elif axis == "column":
		start_row = 0 if start_at_first else current_row
		selected = [
			(row_line, cells[min(current_column, len(cells) - 1)]) for row_line, cells in rows[start_row:]
		]
	else:
		raise ValueError(f"Unknown table axis {axis!r}")
	last_line, last_cell = selected[-1]
	return [cell["text"] for _, cell in selected], (last_line, last_cell["content_start"])
