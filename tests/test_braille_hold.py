import os
import sys
import unittest

_MOD_DIR = os.path.abspath(
	os.path.join(os.path.dirname(__file__), "..", "addon", "globalPlugins", "invisinote")
)
if _MOD_DIR not in sys.path:
	sys.path.insert(0, _MOD_DIR)

import _braille  # noqa: E402


class FakeRegion:
	def __init__(self, text):
		self.text = text
		self.updated = False

	def update(self):
		self.updated = True


class FakeBuffer:
	def __init__(self):
		self.regions = []
		self.updates = 0

	def clear(self):
		self.regions = []

	def update(self):
		self.updates += 1


class FakeTimer:
	def __init__(self):
		self.stopped = False

	def Stop(self):
		self.stopped = True


class FakeHandler:
	def __init__(self):
		self.mainBuffer = FakeBuffer()
		self.messageBuffer = FakeBuffer()
		self.buffer = self.mainBuffer
		self._messageCallLater = None
		self.updates = 0
		self.timer_resets = 0

	def update(self):
		self.updates += 1

	def _resetMessageTimer(self):
		self.timer_resets += 1


class ShowHeldTests(unittest.TestCase):
	def test_show_held_displays_text_and_switches_buffer(self):
		h = FakeHandler()
		region = _braille.show_held(h, "hello", FakeRegion)
		self.assertEqual(h.messageBuffer.regions, [region])
		self.assertEqual(region.text, "hello")
		self.assertTrue(region.updated)
		self.assertIs(h.buffer, h.messageBuffer)
		self.assertEqual(h.messageBuffer.updates, 1)
		self.assertEqual(h.updates, 1)

	def test_show_held_replaces_previous_message(self):
		h = FakeHandler()
		_braille.show_held(h, "first", FakeRegion)
		second = _braille.show_held(h, "second", FakeRegion)
		self.assertEqual(h.messageBuffer.regions, [second])

	def test_show_held_stops_pending_timer(self):
		h = FakeHandler()
		timer = FakeTimer()
		h._messageCallLater = timer
		_braille.show_held(h, "hello", FakeRegion)
		self.assertTrue(timer.stopped)
		self.assertIsNone(h._messageCallLater)

	def test_show_held_noop_without_handler_or_text(self):
		self.assertIsNone(_braille.show_held(None, "x", FakeRegion))
		h = FakeHandler()
		self.assertIsNone(_braille.show_held(h, None, FakeRegion))
		self.assertIs(h.buffer, h.mainBuffer)
		self.assertEqual(h.messageBuffer.regions, [])

	def test_show_held_shows_empty_text(self):
		# A blank note line must replace the previous line, like ui.message("") does.
		h = FakeHandler()
		_braille.show_held(h, "previous", FakeRegion)
		region = _braille.show_held(h, "", FakeRegion)
		self.assertEqual(h.messageBuffer.regions, [region])
		self.assertEqual(region.text, "")

	def test_show_held_records_key_count(self):
		# NVDA dismisses a message on the next update once keyCounter exceeds this value.
		h = FakeHandler()
		h._keyCountForLastMessage = 3
		_braille.show_held(h, "hello", FakeRegion, key_count=42)
		self.assertEqual(h._keyCountForLastMessage, 42)

	def test_speech_output_mode_writes_main_buffer(self):
		# In "Display speech" braille mode NVDA draws mainBuffer; a message buffer would block it.
		h = FakeHandler()
		region = _braille.show_held(h, "hello", FakeRegion, speech_output=True)
		self.assertEqual(h.mainBuffer.regions, [region])
		self.assertIs(h.buffer, h.mainBuffer)
		self.assertEqual(h.messageBuffer.regions, [])
		self.assertFalse(_braille.region_is_current(h, region))


class HoldWrapperTests(unittest.TestCase):
	def test_wrapper_suppresses_timer_while_held(self):
		h = FakeHandler()
		timer = FakeTimer()
		h._messageCallLater = timer
		_braille.install_hold(h, lambda: True)
		h._resetMessageTimer()
		self.assertEqual(h.timer_resets, 0)
		self.assertTrue(timer.stopped)
		self.assertIsNone(h._messageCallLater)

	def test_wrapper_passes_through_when_not_held(self):
		h = FakeHandler()
		_braille.install_hold(h, lambda: False)
		h._resetMessageTimer()
		self.assertEqual(h.timer_resets, 1)

	def test_uninstall_restores_original(self):
		h = FakeHandler()
		original = h._resetMessageTimer
		uninstall = _braille.install_hold(h, lambda: True)
		uninstall()
		self.assertEqual(h._resetMessageTimer, original)
		self.assertNotIn("_resetMessageTimer", vars(h))
		h._resetMessageTimer()
		self.assertEqual(h.timer_resets, 1)


class MessageHoldTests(unittest.TestCase):
	def test_show_installs_hold_on_handler(self):
		h = FakeHandler()
		hold = _braille.MessageHold()
		hold.show(h, "mine", FakeRegion)
		self.assertTrue(hold.is_held())
		h._resetMessageTimer()
		self.assertEqual(h.timer_resets, 0)

	def test_reinstalls_when_handler_replaced(self):
		# NVDA+CTRL+R re-creates braille.handler without reloading plugins.
		old, new = FakeHandler(), FakeHandler()
		hold = _braille.MessageHold()
		hold.show(old, "a", FakeRegion)
		hold.show(new, "b", FakeRegion)
		self.assertNotIn("_resetMessageTimer", vars(old))
		new._resetMessageTimer()
		self.assertEqual(new.timer_resets, 0)

	def test_close_restores_handler(self):
		h = FakeHandler()
		hold = _braille.MessageHold()
		hold.show(h, "a", FakeRegion)
		hold.close()
		self.assertNotIn("_resetMessageTimer", vars(h))
		self.assertFalse(hold.is_held())


class RegionIsCurrentTests(unittest.TestCase):
	def test_region_is_current_by_identity(self):
		h = FakeHandler()
		region = _braille.show_held(h, "mine", FakeRegion)
		self.assertTrue(_braille.region_is_current(h, region))
		h.messageBuffer.regions = [FakeRegion("mine")]
		self.assertFalse(_braille.region_is_current(h, region))

	def test_region_not_current_when_display_back_on_main_buffer(self):
		h = FakeHandler()
		region = _braille.show_held(h, "mine", FakeRegion)
		h.buffer = h.mainBuffer
		self.assertFalse(_braille.region_is_current(h, region))

	def test_region_is_current_false_for_none(self):
		h = FakeHandler()
		self.assertFalse(_braille.region_is_current(h, None))
		self.assertFalse(_braille.region_is_current(None, object()))


if __name__ == "__main__":
	unittest.main()
