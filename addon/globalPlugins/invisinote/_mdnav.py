# Markdown element finder for Invisinote's quick navigation.
# Pure standard library: no NVDA imports, so it can be unit-tested on its own.
# Works on the raw lines of a note (they may still end with "\n" or "\r\n").

import re

KINDS = ("heading", "list_item", "list", "table", "quote", "code")

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_ATX = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]|$)")
_SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
_HR = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_ITEM = re.compile(r"^[ \t]*(?:[-*+]|\d{1,9}[.)])[ \t]+\S")
_QUOTE = re.compile(r"^ {0,3}>")
_DEFINITION = re.compile(r"^ {0,3}\[[^\]]+\]:")

_CODE_SPAN = re.compile(r"(`+).+?\1")
_IMAGE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])?")
_INLINE_LINK = re.compile(r"\[[^\]]+\]\([^)]*\)")
_REF_LINK = re.compile(r"\[[^\]]+\]\[[^\]]*\]")
_AUTOLINK = re.compile(r"<(?:https?://|www\.)[^>\s]+>")
_BARE_URL = re.compile(r"(?:https?://|www\.)[^\s<>]+")
_BARE_TRAILING = ".,;:!?)"

# Line states from the fence pass.
_TEXT, _OPEN, _CLOSE, _CODE, _META = "text", "open", "close", "code", "meta"


def _strip(line):
	return line.rstrip("\r\n")


def _front_matter_end(texts):
	"""Index of the closing line of YAML front matter at the top of the note, or -1."""
	if not texts or texts[0].strip() != "---":
		return -1
	for i in range(1, len(texts)):
		if texts[i].strip() in ("---", "..."):
			return i
	return -1


def _fence_states(texts):
	meta_end = _front_matter_end(texts)
	states = [_META] * (meta_end + 1)
	fence = None
	for s in texts[meta_end + 1 :]:
		m = _FENCE.match(s)
		if m and fence is None and m.group(1)[0] == "`" and "`" in s[m.end() :]:
			# A backtick fence's info string cannot contain a backtick (CommonMark),
			# so "```npm install``` then run it" is inline code, not a fence.
			m = None
		if fence is None:
			if m:
				fence = (m.group(1)[0], len(m.group(1)))
				states.append(_OPEN)
			else:
				states.append(_TEXT)
		elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not s[m.end() :].strip():
			fence = None
			states.append(_CLOSE)
		else:
			states.append(_CODE)
	return states


def _is_blank(s):
	return not s.strip()


def _is_item(s):
	return bool(_ITEM.match(s)) and not _HR.match(s)


def _heading_level(texts, states, i):
	if states[i] != _TEXT:
		return None
	s = texts[i]
	m = _ATX.match(s)
	if m:
		return len(m.group(1))
	if _is_blank(s) or _is_item(s) or _QUOTE.match(s) or _SETEXT.match(s) or _HR.match(s):
		return None
	if i + 1 < len(texts) and states[i + 1] == _TEXT:
		u = _SETEXT.match(texts[i + 1])
		if u:
			return 1 if u.group(1)[0] == "=" else 2
	return None


def _is_delimiter_row(s):
	stripped = s.strip()
	return "-" in stripped and "|" in stripped and set(stripped) <= set("|-: \t")


def _starts(lines, kind, level):
	texts = [_strip(line) for line in lines]
	states = _fence_states(texts)
	n = len(texts)
	starts = []
	if kind == "heading":
		for i in range(n):
			lvl = _heading_level(texts, states, i)
			if lvl is not None and (level is None or lvl == level):
				starts.append(i)
	elif kind == "list_item":
		starts = [i for i in range(n) if states[i] == _TEXT and _is_item(texts[i])]
	elif kind == "list":
		in_list = False
		after_blank = False
		for i in range(n):
			s = texts[i]
			if states[i] == _TEXT and _is_blank(s):
				after_blank = True
				continue
			if states[i] != _TEXT:
				in_list = False
			elif _is_item(s):
				if not in_list:
					starts.append(i)
				in_list = True
			elif not (in_list and (s[:1] in (" ", "\t") or not after_blank)):
				# Indented lines, and unindented text wrapped directly under an item
				# (no blank line between), continue the list.
				in_list = False
			after_blank = False
	elif kind == "table":
		for i in range(n - 1):
			if (
				states[i] == _TEXT
				and states[i + 1] == _TEXT
				and "|" in texts[i]
				and not _is_delimiter_row(texts[i])
				and _is_delimiter_row(texts[i + 1])
			):
				starts.append(i)
	elif kind == "quote":
		prev = False
		for i in range(n):
			cur = states[i] == _TEXT and bool(_QUOTE.match(texts[i]))
			if cur and not prev:
				starts.append(i)
			prev = cur
	elif kind == "code":
		starts = [i for i in range(n) if states[i] == _OPEN]
	else:
		raise ValueError(f"unknown kind: {kind!r}")
	return starts


def find_block(lines, start, direction, kind, level=None):
	"""Return the index of the next (direction=1) or previous (-1) element of `kind`,
	searching strictly after or before `start`. Block kinds return the block's first line."""
	starts = _starts(lines, kind, level)
	if direction > 0:
		return next((i for i in starts if i > start), None)
	return next((i for i in reversed(starts) if i < start), None)


def _mask(text, pattern):
	return pattern.sub(lambda m: " " * len(m.group(0)), text)


def _line_links(s):
	"""(start, end) spans of links on one line, in order."""
	if _DEFINITION.match(s):
		return []
	work = _mask(s, _CODE_SPAN)
	work = _mask(work, _IMAGE)
	spans = []
	for pattern in (_INLINE_LINK, _REF_LINK, _AUTOLINK):
		for m in pattern.finditer(work):
			spans.append((m.start(), m.end()))
		work = _mask(work, pattern)
	for m in _BARE_URL.finditer(work):
		end = m.end()
		while end > m.start() and s[end - 1] in _BARE_TRAILING:
			end -= 1
		if end > m.start():
			spans.append((m.start(), end))
	return sorted(spans)


def find_link(lines, line_index, char_index, direction):
	"""Return (line, char_start, raw_text) of the next/previous link, or None."""
	texts = [_strip(line) for line in lines]
	states = _fence_states(texts)

	def links(i):
		if states[i] != _TEXT:
			return []
		return [(i, a, texts[i][a:b]) for a, b in _line_links(texts[i])]

	if not texts or not 0 <= line_index < len(texts):
		return None
	if direction > 0:
		hit = next((link for link in links(line_index) if link[1] > char_index), None)
		if hit:
			return hit
		for i in range(line_index + 1, len(texts)):
			found = links(i)
			if found:
				return found[0]
	else:
		hit = next((link for link in reversed(links(line_index)) if link[1] < char_index), None)
		if hit:
			return hit
		for i in range(line_index - 1, -1, -1):
			found = links(i)
			if found:
				return found[-1]
	return None
