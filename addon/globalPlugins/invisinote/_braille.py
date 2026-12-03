"""Show Invisinote messages in braille and hold them until the user's next action.

NVDA's ``braille.handler.message()`` returns early when messages are disabled and re-arms its
timeout whenever the user pans, so a held message is shown here directly and NVDA's timer is
told to skip it while it is still on the display. Stdlib only: the NVDA braille handler and
region class are passed in, so this is unit-testable with fakes.
"""


def _stop_message_timer(handler):
	timer = getattr(handler, "_messageCallLater", None)
	if timer:
		timer.Stop()
		handler._messageCallLater = None


def show_held(handler, text, region_cls, key_count=None, speech_output=False):
	"""Display ``text`` with no timeout and return its region (None if nothing was shown).

	``key_count`` is NVDA's current ``keyboardHandler.keyCounter``: NVDA dismisses a message on
	the next display update once the counter exceeds the value recorded for it, so it must be
	recorded here as ``message()`` does. ``speech_output`` is True in NVDA's "Display speech"
	braille mode, where NVDA draws ``mainBuffer``: a message buffer there would never be dismissed
	and would block speech output, so the text goes into ``mainBuffer`` like spoken text does.
	Empty text is shown (as an empty line), matching ``braille.handler.message("")``.
	"""
	if handler is None or text is None:
		return None
	region = region_cls(text)
	region.update()
	if speech_output:
		handler.mainBuffer.regions = [region]
		handler.mainBuffer.update()
		if handler.buffer is handler.mainBuffer:
			handler.update()
		return region
	buffer = handler.messageBuffer
	if handler.buffer is buffer:
		buffer.clear()
	else:
		handler.buffer = buffer
	buffer.regions.append(region)
	buffer.update()
	handler.update()
	_stop_message_timer(handler)
	if key_count is not None:
		handler._keyCountForLastMessage = key_count
	return region


def region_is_current(handler, region):
	"""True while ``region`` is the message on the display (identity, never equality)."""
	if handler is None or region is None:
		return False
	buffer = handler.messageBuffer
	return handler.buffer is buffer and bool(buffer.regions) and buffer.regions[0] is region


def install_hold(handler, is_held):
	"""Wrap ``handler._resetMessageTimer`` so it does nothing while ``is_held()``.

	Returns an ``uninstall()`` that restores the original method.
	"""
	original = handler._resetMessageTimer

	def _reset_message_timer(*args, **kwargs):
		if is_held():
			_stop_message_timer(handler)
			return None
		return original(*args, **kwargs)

	handler._resetMessageTimer = _reset_message_timer

	def uninstall():
		# Only remove our own wrapper; if something wrapped on top of it, leave theirs intact.
		if handler.__dict__.get("_resetMessageTimer") is _reset_message_timer:
			del handler._resetMessageTimer

	return uninstall


class MessageHold:
	"""Tracks Invisinote's held message and keeps the timer wrapper on the live handler.

	NVDA+CTRL+R (revert configuration) re-creates ``braille.handler`` without reloading plugins,
	so the wrapper is (re)installed on whichever handler a message is shown on.
	"""

	def __init__(self):
		self._handler = None
		self._uninstall = None
		self.region = None

	def is_held(self):
		return region_is_current(self._handler, self.region)

	def show(self, handler, text, region_cls, key_count=None, speech_output=False):
		if handler is not self._handler:
			self.close()
			if handler is not None:
				self._uninstall = install_hold(handler, self.is_held)
				self._handler = handler
		self.region = show_held(handler, text, region_cls, key_count, speech_output)
		return self.region

	def close(self):
		if self._uninstall:
			self._uninstall()
		self._uninstall = None
		self._handler = None
		self.region = None
