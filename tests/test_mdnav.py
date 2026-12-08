import os
import sys
import unittest

_MOD_DIR = os.path.abspath(
	os.path.join(os.path.dirname(__file__), "..", "addon", "globalPlugins", "invisinote")
)
if _MOD_DIR not in sys.path:
	sys.path.insert(0, _MOD_DIR)

import _mdnav  # noqa: E402
import _mnpatterns as P  # noqa: E402

DOC = [
	"# Title\n",  # 0
	"Text with **bold** and *it* and ~~gone~~ and [^1] and $x$.\n",  # 1
	"See [A](https://a.example) and ![pic](p.png) and `code`.\n",  # 2
	"\n",  # 3
	"- one\n",  # 4
	"  - nested\n",  # 5
	"- two\n",  # 6
	"- [ ] task\n",  # 7
	"\n",  # 8
	"---\n",  # 9
	"> quote a\n",  # 10
	"> quote b\n",  # 11
	"| Name | Role |\n",  # 12
	"| ---- | ---- |\n",  # 13
	"| Ada  |      |\n",  # 14
	"```python\n",  # 15
	"# a hash line inside the fence (upstream H does not skip fences)\n",  # 16
	"```\n",  # 17
	"## Two {#two}\n",  # 18
	"[jump](#two)",  # 19 no trailing newline
]


class LineAndInlineTests(unittest.TestCase):
	def test_line_kinds(self):
		self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_HEADING), _mdnav.Hit(16, None, DOC[16]))
		self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.getHeadingRegex(2)).line, 18)
		self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_LIST_ITEM).line, 4)
		self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_SEPARATOR).line, 9)
		self.assertEqual(_mdnav.find_line(DOC, 0, 1, P.RE_CHECKBOX).line, 7)
		self.assertIsNone(_mdnav.find_line(DOC, 0, -1, P.RE_HEADING))

	def test_inline_kinds(self):
		self.assertEqual(
			_mdnav.find_inline(DOC, 0, 0, 1, P.RE_BOLD), _mdnav.Hit(1, DOC[1].index("**"), "**bold**")
		)
		self.assertEqual(_mdnav.find_inline(DOC, 1, 0, 1, P.RE_STRIKETHROUGH).text, "~~gone~~")
		self.assertEqual(_mdnav.find_inline(DOC, 1, 0, 1, P.RE_FOOTNOTE).text, "[^1]")
		self.assertEqual(_mdnav.find_inline(DOC, 1, 0, 1, P.RE_LATEX_MATH).text, "$x$")
		link = _mdnav.find_inline(DOC, 1, 0, 1, P.RE_LINK)
		self.assertEqual((link.line, link.text), (2, "[A](https://a.example)"))
		self.assertEqual(_mdnav.find_inline(DOC, 2, link.char, 1, P.RE_IMAGE).text, "![pic](p.png)")
		self.assertEqual(_mdnav.find_inline(DOC, 2, link.char, 1, P.RE_LINK).line, 19)  # image is not a link

	def test_last_line_without_newline(self):
		lines = ["a\n", "***"]
		self.assertEqual(_mdnav.find_line(lines, 0, 1, P.RE_SEPARATOR).line, 1)
		self.assertEqual(_mdnav.find_inline(DOC, 18, 0, 1, P.RE_LINK), _mdnav.Hit(19, 0, "[jump](#two)"))


class BlockTests(unittest.TestCase):
	def test_blocks_and_lists(self):
		self.assertEqual(_mdnav.find_block(DOC, 0, 1, P.RE_LIST_ITEM).line, 4)
		self.assertEqual(_mdnav.find_block(DOC, 4, 1, P.RE_LIST_ITEM).line, 5)  # nested list starts a list
		self.assertEqual(_mdnav.find_block(DOC, 0, 1, P.RE_TABLE).line, 12)
		self.assertEqual(_mdnav.find_block(DOC, 0, 1, P.RE_BLOCKQUOTE).line, 10)
		self.assertEqual(_mdnav.find_block(DOC, 11, -1, P.RE_BLOCKQUOTE).line, 10)

	def test_code(self):
		self.assertEqual(_mdnav.find_code(DOC, 0, 0, 1), _mdnav.Hit(2, DOC[2].index("`code`"), "`code`"))
		self.assertEqual(_mdnav.find_code(DOC, 3, 0, 1).line, 15)

	def test_block_end_at_document_end(self):
		lines = ["> a\n", "> b"]
		self.assertEqual(_mdnav.block_boundary(lines, 0, 1).line, 1)
		self.assertEqual(_mdnav.block_boundary(DOC, 11, -1).line, 10)
		self.assertIsNone(_mdnav.block_boundary(DOC, 0, 1))


class LinkAndTableTests(unittest.TestCase):
	def test_link_at_boundaries(self):
		close = DOC[19].index(")")
		self.assertEqual(_mdnav.link_at(DOC, 19, close)[2], "#two")
		self.assertIsNone(_mdnav.link_at(DOC, 19, close + 1))
		self.assertEqual(_mdnav.anchor_line(DOC, "two"), 18)

	def test_link_action(self):
		# What Space/Enter do at a position: follow an anchor, open a URL or absolute path,
		# or None (let NVDA and the app handle the key, as if Invisinote weren't there).
		# User decision: only http(s) addresses open; file paths, programs and other schemes don't.
		lines = [
			"[go](#two) [web](https://a.example) [plain](http://b.example) [abs](C:/x/y.txt) "
			"[bat](file:///C:/run.bat) [mail](mailto:a@b.c) [rel](other.md) plain\n"
		]
		self.assertEqual(_mdnav.link_action(lines, 0, 1), ("anchor", "#two"))
		self.assertEqual(_mdnav.link_action(lines, 0, lines[0].index("[web]")), ("open", "https://a.example"))
		self.assertEqual(
			_mdnav.link_action(lines, 0, lines[0].index("[plain]")), ("open", "http://b.example")
		)
		for label in ("[abs]", "[bat]", "[mail]", "[rel]"):
			self.assertIsNone(_mdnav.link_action(lines, 0, lines[0].index(label)), label)
		self.assertIsNone(_mdnav.link_action(lines, 0, lines[0].rindex("plain")))
		self.assertIsNone(_mdnav.link_action([], 0, 0))

	def test_table_column_from_char(self):
		self.assertEqual(_mdnav.table_move(DOC, 12, 0, column_offset=1).text, "Role")
		self.assertEqual(_mdnav.table_move(DOC, 12, 999, row_offset=1).line, 13)  # last column, next row
		self.assertEqual(_mdnav.table_move(DOC, 12, 0, column_offset=-1), "edge")
		self.assertEqual(_mdnav.table_move(DOC, 0, 0, row_offset=1), "not_in_table")
		cells, last = _mdnav.table_read(DOC, 14, 0, "row", start_at_first=True)
		self.assertEqual(cells, ["Ada", ""])


class EmptyNoteTests(unittest.TestCase):
	def test_empty_note_never_raises(self):
		for lines in ([], ["\n"]):
			with self.subTest(lines=lines):
				self.assertIsNone(_mdnav.find_line(lines, 0, 1, P.RE_HEADING))
				self.assertIsNone(_mdnav.find_inline(lines, 0, 0, 1, P.RE_LINK))
				self.assertIsNone(_mdnav.find_block(lines, 0, 1, P.RE_TABLE))
				self.assertIsNone(_mdnav.find_code(lines, 0, 0, -1))
				self.assertIsNone(_mdnav.block_boundary(lines, 0, 1))
				self.assertIsNone(_mdnav.link_at(lines, 0, 0))
				self.assertEqual(_mdnav.table_move(lines, 0, 0, row_offset=1), "not_in_table")


if __name__ == "__main__":
	unittest.main()
