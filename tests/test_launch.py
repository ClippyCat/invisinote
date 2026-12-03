import os
import sys
import unittest

_MOD_DIR = os.path.abspath(
	os.path.join(os.path.dirname(__file__), "..", "addon", "globalPlugins", "invisinote")
)
if _MOD_DIR not in sys.path:
	sys.path.insert(0, _MOD_DIR)

import _launch  # noqa: E402


class FakeStartfile:
	def __init__(self, failing_ops=()):
		self.failing_ops = set(failing_ops)
		self.calls = []

	def __call__(self, path, *operation):
		op = operation[0] if operation else None
		self.calls.append((path, op))
		if op in self.failing_ops:
			raise OSError("no association")


class OpenForEditingTests(unittest.TestCase):
	def test_uses_edit_verb_when_registered(self):
		fake = FakeStartfile()
		_launch.open_for_editing("C:\\notes\\run.bat", startfile=fake)
		self.assertEqual(fake.calls, [("C:\\notes\\run.bat", "edit")])

	def test_falls_back_to_default_action_without_edit_verb(self):
		fake = FakeStartfile(failing_ops={"edit"})
		_launch.open_for_editing("C:\\notes\\a.txt", startfile=fake)
		self.assertEqual(fake.calls, [("C:\\notes\\a.txt", "edit"), ("C:\\notes\\a.txt", None)])

	def test_raises_when_both_attempts_fail(self):
		fake = FakeStartfile(failing_ops={"edit", None})
		with self.assertRaises(OSError):
			_launch.open_for_editing("C:\\notes\\gone.txt", startfile=fake)


if __name__ == "__main__":
	unittest.main()
