import os
import sys
import unittest

_MOD_DIR = os.path.abspath(
	os.path.join(os.path.dirname(__file__), "..", "addon", "globalPlugins", "invisinote")
)
if _MOD_DIR not in sys.path:
	sys.path.insert(0, _MOD_DIR)

import _mdnav  # noqa: E402

NOTE = [
	"# Title\n",  # 0
	"intro #hashtag\n",  # 1
	"\n",  # 2
	"Sub\n",  # 3  setext level 2 title
	"---\n",  # 4
	"- one\n",  # 5  list A start
	"- two\n",  # 6
	"\n",  # 7
	"1) three\n",  # 8  same list (blank gap only after list item)
	"\n",  # 9
	"para\n",  # 10 paragraph after a blank line ends the list
	"* again\n",  # 11 list B start
	"```py\n",  # 12 code start
	"# not heading\n",  # 13
	"```\n",  # 14
	"> quote a\n",  # 15
	"> quote b\n",  # 16
	"| a | b |\n",  # 17 table start
	"|---|:-:|\n",  # 18
	"| 1 | 2 |\n",  # 19
	"## Two\n",  # 20
	"\n",  # 21
	"***\n",  # 22 rule, not list
]


class FindBlockTests(unittest.TestCase):
	def test_headings_forward_and_levels(self):
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "heading"), 3)
		self.assertEqual(_mdnav.find_block(NOTE, 3, 1, "heading"), 20)
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "heading", 2), 3)
		self.assertIsNone(_mdnav.find_block(NOTE, 0, 1, "heading", 1))
		self.assertEqual(_mdnav.find_block(NOTE, 20, -1, "heading"), 3)
		self.assertIsNone(_mdnav.find_block(NOTE, 0, -1, "heading"))  # exclusive start

	def test_hashtag_and_fenced_hash_not_headings(self):
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "heading"), 3)  # line 1 skipped
		self.assertEqual(_mdnav.find_block(NOTE, 12, 1, "heading"), 20)  # skips line 13

	def test_lists_and_items(self):
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "list"), 5)
		self.assertEqual(_mdnav.find_block(NOTE, 6, 1, "list"), 11)  # 8 is same list
		self.assertEqual(_mdnav.find_block(NOTE, 8, -1, "list"), 5)  # back to block start
		self.assertEqual(_mdnav.find_block(NOTE, 6, 1, "list_item"), 8)
		self.assertIsNone(_mdnav.find_block(NOTE, 11, 1, "list_item"))  # *** is a rule

	def test_table_quote_code(self):
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "table"), 17)
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "quote"), 15)
		self.assertIsNone(_mdnav.find_block(NOTE, 15, 1, "quote"))  # 16 is same quote
		self.assertEqual(_mdnav.find_block(NOTE, 16, -1, "quote"), 15)
		self.assertEqual(_mdnav.find_block(NOTE, 0, 1, "code"), 12)
		self.assertIsNone(_mdnav.find_block(NOTE, 12, 1, "code"))  # closing fence is not a block

	def test_crlf_lines(self):
		lines = ["text\r\n", "## Two\r\n", "- a\r\n"]
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "heading", 2), 1)
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "list_item"), 2)

	def test_unclosed_fence_runs_to_end(self):
		lines = ["x\n", "~~~~\n", "# hidden\n", "~~~\n", "- hidden\n"]
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "code"), 1)
		self.assertIsNone(_mdnav.find_block(lines, 0, 1, "heading"))
		self.assertIsNone(_mdnav.find_block(lines, 0, 1, "list_item"))


class ReviewFixTests(unittest.TestCase):
	def test_inline_triple_backticks_do_not_open_fence(self):
		lines = ["intro\n", "```npm install``` then run it\n", "# Real heading\n", "[x](http://a)\n"]
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "heading"), 2)
		self.assertIsNone(_mdnav.find_block(lines, 0, 1, "code"))
		self.assertEqual(_mdnav.find_link(lines, 0, 0, 1), (3, 0, "[x](http://a)"))

	def test_front_matter_is_not_content(self):
		lines = ["---\n", "title: x\n", "tags: a\n", "---\n", "- item\n", "## Real\n"]
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "heading"), 5)
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "list"), 4)

	def test_wrapped_list_text_continues_list(self):
		lines = ["- one\n", "wrapped\n", "- two\n", "\n", "para\n", "\n", "- three\n"]
		self.assertEqual(_mdnav.find_block(lines, 0, 1, "list"), 6)


class FindLinkTests(unittest.TestCase):
	def test_link_stepping_same_line(self):
		lines = [
			"See [A](http://a) and `[no](x)` ![img](p.png) [B][r] <https://c>\n",
			"[r]: http://ref\n",
			"bare https://d.example and www.e.example\n",
		]
		self.assertEqual(_mdnav.find_link(lines, 0, 0, 1), (0, 4, "[A](http://a)"))
		self.assertEqual(_mdnav.find_link(lines, 0, 4, 1)[2], "[B][r]")
		self.assertEqual(_mdnav.find_link(lines, 0, lines[0].index("[B]"), 1)[2], "<https://c>")
		nxt = _mdnav.find_link(lines, 0, lines[0].index("<https"), 1)
		self.assertEqual(nxt, (2, 5, "https://d.example"))  # line 1 definition skipped
		self.assertEqual(_mdnav.find_link(lines, 2, 5, 1)[2], "www.e.example")
		self.assertEqual(_mdnav.find_link(lines, 2, 5, -1)[2], "<https://c>")
		self.assertIsNone(_mdnav.find_link(lines, 0, 4, -1))
		self.assertIsNone(_mdnav.find_link(lines, 0, 0, -1))


if __name__ == "__main__":
	unittest.main()
