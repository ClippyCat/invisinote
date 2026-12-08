import re
import os
import ui
import api
import wx
import gui
from gui import guiHelper, nvdaControls, settingsDialogs
import subprocess
import globalVars
import globalPluginHandler
import characterProcessing
import languageHandler
import scriptHandler
import addonHandler
import braille
import config
import keyboardHandler
import nvwave
import winsound
from urllib.parse import unquote
from scriptHandler import script
from logHandler import log

from . import _braille, _launch, _mdnav, _mnpatterns

# Bind `_` (and the other gettext builtins) to this add-on's own catalog.
# Without this, `_` resolves to NVDA's core catalog, which does not contain our
# strings, so every message falls back to English even when a translation exists.
addonHandler.initTranslation()


# Markdown navigation commands, ported from Markdown Navigator. Bound only while the mode is
# on (Shift = previous). Main-row digits only: numpad digits are NVDA review keys.
# Escape is never bound. (name, key, kind, pattern attribute or heading level)
_MD_ELEMENTS = (
	("heading", "h", "line", "RE_HEADING"),
	("list_item", "i", "line", "RE_LIST_ITEM"),
	("separator", "s", "line", "RE_SEPARATOR"),
	("checkbox", "x", "line", "RE_CHECKBOX"),
	("list", "l", "block", "RE_LIST_ITEM"),
	("table", "t", "block", "RE_TABLE"),
	("quote", "q", "block", "RE_BLOCKQUOTE"),
	("code", "c", "code", None),
	("link", "k", "inline", "RE_LINK"),
	("image", "g", "inline", "RE_IMAGE"),
	("bold", "b", "inline", "RE_BOLD"),
	("italic", "e", "inline", "RE_ITALIC"),
	("strikethrough", "d", "inline", "RE_STRIKETHROUGH"),
	("footnote", "f", "inline", "RE_FOOTNOTE"),
	("math", "m", "inline", "RE_LATEX_MATH"),
) + tuple((f"heading{n}", str(n), "line", n) for n in range(1, 7))


def _md_regex(pattern):
	if pattern is None:
		return None
	if isinstance(pattern, int):
		return _mnpatterns.getHeadingRegex(pattern)
	return getattr(_mnpatterns, pattern)


_MD_ELEMENT_INFO = {name: (kind, _md_regex(pattern)) for name, _key, kind, pattern in _MD_ELEMENTS}

_MD_TABLE_MOVES = {
	# script suffix: (gesture, row offset, column offset, to edge)
	"previous_column": ("kb:control+alt+leftArrow", 0, -1, False),
	"next_column": ("kb:control+alt+rightArrow", 0, 1, False),
	"previous_row": ("kb:control+alt+upArrow", -1, 0, False),
	"next_row": ("kb:control+alt+downArrow", 1, 0, False),
	"first_row": ("kb:control+alt+pageUp", -1, 0, True),
	"last_row": ("kb:control+alt+pageDown", 1, 0, True),
	"first_column": ("kb:control+alt+home", 0, -1, True),
	"last_column": ("kb:control+alt+end", 0, 1, True),
}
_MD_TABLE_READS = {
	# script suffix: (gesture, axis, start at first cell, move to the last cell read)
	"speak_row": ("kb:NVDA+control+alt+leftArrow", "row", True, False),
	"speak_column": ("kb:NVDA+control+alt+upArrow", "column", True, False),
	"say_all_row": ("kb:NVDA+control+alt+rightArrow", "row", False, True),
	"say_all_column": ("kb:NVDA+control+alt+downArrow", "column", False, True),
}

_MD_GESTURES = {}
for _name, _key, _kind, _pattern in _MD_ELEMENTS:
	_MD_GESTURES[f"kb:{_key}"] = f"md_{_name}_next"
	_MD_GESTURES[f"kb:shift+{_key}"] = f"md_{_name}_previous"
for _name, _spec in {**_MD_TABLE_MOVES, **_MD_TABLE_READS}.items():
	_MD_GESTURES[_spec[0]] = f"md_table_{_name}"
_MD_GESTURES.update(
	{
		"kb:,": "md_block_end",
		"kb:shift+,": "md_block_start",
		"kb:space": "md_activate",
		"kb:enter": "md_activate",
		"kb:numpadEnter": "md_activate",
		"kb:NVDA+k": "md_link_destination",
	}
)
del _name, _key, _kind, _pattern, _spec


def _md_not_found(name, direction):
	# Markdown Navigator's exact wording.
	if name.startswith("heading") and name != "heading":
		level = int(name[len("heading") :])
		if direction > 0:
			return _("No next heading at level {i}").format(i=level)
		return _("No previous heading at level {i}").format(i=level)
	messages = {
		"heading": (_("no next heading"), _("no previous heading")),
		"list_item": (_("no next list item"), _("no previous list item")),
		"separator": (_("no next separator"), _("no previous separator")),
		"checkbox": (_("no next check box"), _("no previous check box")),
		"list": (_("no next list"), _("no previous list")),
		"table": (_("no next table"), _("no previous table")),
		"quote": (_("no next block quote"), _("no previous block quote")),
		"code": (_("no next code"), _("no previous code")),
		"link": (_("no next link"), _("no previous link")),
		"image": (_("no next graphic"), _("no previous graphic")),
		"bold": (_("no next bold"), _("no previous bold")),
		"italic": (_("no next italic"), _("no previous italic")),
		"strikethrough": (_("no next strikethrough"), _("no previous strikethrough")),
		"footnote": (_("no next footnote"), _("no previous footnote")),
		"math": (_("no next math formula"), _("no previous math formula")),
	}
	pair = messages[name]
	return pair[0] if direction > 0 else pair[1]


def _note_encodings():
	return [
		(_("UTF-8"), "utf-8"),
		(_("UTF-8 with BOM"), "utf-8-sig"),
		(_("Big5 (Traditional Chinese)"), "big5"),
		(_("GB18030 (Simplified Chinese)"), "gb18030"),
		(_("Windows-1252"), "cp1252"),
		(_("Latin-1"), "latin-1"),
	]


def _encoding_label(codec):
	for label, c in _note_encodings():
		if c == codec:
			return label
	return codec


def _braille_speech_output_mode():
	# NVDA 2024.2+ "Braille mode: Display speech" (config value "speechOutput"); absent in older NVDA.
	try:
		return config.conf["braille"]["mode"] == "speechOutput"
	except Exception:
		return False


class InvisinoteSettingsPanel(settingsDialogs.SettingsPanel):
	title = _("Invisinote")
	plugin = None

	def makeSettings(self, settingsSizer):
		plugin = self.plugin
		self._paths = list(plugin.paths) if plugin else []
		self._file_types = list(plugin.fileTypes) if plugin else []

		paths_box = wx.StaticBoxSizer(wx.StaticBox(self, label=_("Folders")), wx.VERTICAL)
		self._paths_listbox = wx.ListBox(self, choices=self._paths)
		paths_box.Add(self._paths_listbox, proportion=1, flag=wx.EXPAND | wx.ALL, border=5)
		paths_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
		add_folder_btn = wx.Button(self, label=_("Add folder"))
		remove_folder_btn = wx.Button(self, label=_("Remove folder"))
		paths_btn_sizer.Add(add_folder_btn, flag=wx.RIGHT, border=5)
		paths_btn_sizer.Add(remove_folder_btn)
		paths_box.Add(paths_btn_sizer, flag=wx.ALL, border=5)
		settingsSizer.Add(paths_box, proportion=1, flag=wx.EXPAND | wx.ALL, border=5)

		types_box = wx.StaticBoxSizer(wx.StaticBox(self, label=_("File types")), wx.VERTICAL)
		self._types_listbox = wx.ListBox(self, choices=self._file_types)
		types_box.Add(self._types_listbox, proportion=1, flag=wx.EXPAND | wx.ALL, border=5)
		types_btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
		add_type_btn = wx.Button(self, label=_("Add type"))
		remove_type_btn = wx.Button(self, label=_("Remove type"))
		types_btn_sizer.Add(add_type_btn, flag=wx.RIGHT, border=5)
		types_btn_sizer.Add(remove_type_btn)
		types_box.Add(types_btn_sizer, flag=wx.ALL, border=5)
		settingsSizer.Add(types_box, proportion=1, flag=wx.EXPAND | wx.ALL, border=5)

		add_folder_btn.Bind(wx.EVT_BUTTON, self._on_add_folder)
		remove_folder_btn.Bind(wx.EVT_BUTTON, self._on_remove_folder)
		add_type_btn.Bind(wx.EVT_BUTTON, self._on_add_type)
		remove_type_btn.Bind(wx.EVT_BUTTON, self._on_remove_type)

		encodings = _note_encodings()
		labels = [e[0] for e in encodings]
		self._encoding_codecs = [e[1] for e in encodings]
		cycle_helper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
		self._braille_only_cb = cycle_helper.addItem(wx.CheckBox(self, label=_("Braille only")))
		self._braille_only_cb.SetValue(plugin.brailleOnly if plugin else False)
		self._md_auto_off_cb = cycle_helper.addItem(
			wx.CheckBox(self, label=_("Turn off Markdown navigation when focus moves"))
		)
		self._md_auto_off_cb.SetValue(plugin.markdownNavAutoOff if plugin else True)
		self._cycle_list = cycle_helper.addLabeledControl(
			_("Cycle encodings"), nvdaControls.CustomCheckListBox, choices=labels
		)
		enabled = plugin.cycleEncodings if plugin else self._encoding_codecs
		for i, codec in enumerate(self._encoding_codecs):
			self._cycle_list.Check(i, codec in enabled)

	def _on_add_folder(self, event):
		dlg = wx.DirDialog(self, _("Choose a folder"))
		if dlg.ShowModal() == wx.ID_OK:
			path = dlg.GetPath()
			if path not in self._paths:
				self._paths.append(path)
				self._paths_listbox.Append(path)
				self._paths_listbox.SetSelection(len(self._paths) - 1)
		dlg.Destroy()

	def _on_remove_folder(self, event):
		idx = self._paths_listbox.GetSelection()
		if idx != wx.NOT_FOUND:
			path = self._paths[idx]
			dlg = wx.MessageDialog(
				self,
				_("Remove folder: {}?").format(path),
				_("Confirm removal"),
				wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
			)
			if dlg.ShowModal() == wx.ID_YES:
				self._paths.pop(idx)
				self._paths_listbox.Delete(idx)
				if self._paths:
					self._paths_listbox.SetSelection(min(idx, len(self._paths) - 1))
			dlg.Destroy()

	def _on_add_type(self, event):
		dlg = wx.TextEntryDialog(self, _("Enter file extension (e.g. md):"), _("Add file type"))
		if dlg.ShowModal() == wx.ID_OK:
			ext = dlg.GetValue().strip().lstrip(".")
			if ext and ext not in self._file_types:
				self._file_types.append(ext)
				self._types_listbox.Append(ext)
				self._types_listbox.SetSelection(len(self._file_types) - 1)
		dlg.Destroy()

	def _on_remove_type(self, event):
		idx = self._types_listbox.GetSelection()
		if idx != wx.NOT_FOUND:
			ext = self._file_types[idx]
			dlg = wx.MessageDialog(
				self,
				_("Remove file type: {}?").format(ext),
				_("Confirm removal"),
				wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
			)
			if dlg.ShowModal() == wx.ID_YES:
				self._file_types.pop(idx)
				self._types_listbox.Delete(idx)
				if self._file_types:
					self._types_listbox.SetSelection(min(idx, len(self._file_types) - 1))
			dlg.Destroy()

	def onSave(self):
		if self.plugin:
			checked = [self._encoding_codecs[i] for i in self._cycle_list.GetCheckedItems()]
			self.plugin.apply_settings(
				self._paths,
				self._file_types,
				checked,
				self._braille_only_cb.GetValue(),
				self._md_auto_off_cb.GetValue(),
			)


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	scriptCategory = _("invisinote")

	def __init__(self):
		super().__init__()
		self.notes = []
		self.currentNoteIndex = 0
		self.currentLineIndex = 0
		self.currentNoteLines = []
		self.currentWordIndex = 0
		self.currentCharIndex = 0
		self.selectionStart = None
		self.selectionEnd = None
		self.paths = []
		self.currentPathIndex = 0
		self.notesPath = ""
		nvdaConfigPath = globalVars.appArgs.configPath
		scratchpadDir = os.path.join(nvdaConfigPath, "scratchpad")
		moduleDir = os.path.dirname(os.path.abspath(__file__))
		if os.path.normcase(moduleDir).startswith(os.path.normcase(scratchpadDir) + os.sep):
			self.configFolder = os.path.join(scratchpadDir, "invisinote")
		else:
			self.configFolder = os.path.join(nvdaConfigPath, "invisinote")
		os.makedirs(self.configFolder, exist_ok=True)
		self.pathsFile = os.path.join(self.configFolder, "paths.txt")
		self.fileTypes = []
		self.fileTypesFile = os.path.join(self.configFolder, "filetypes.txt")
		self._load_paths()
		self._load_file_types()
		self.encoding = "utf-8"
		self.encodingFile = os.path.join(self.configFolder, "encoding.txt")
		self._load_encoding()
		self.cycleEncodings = []
		self.cycleEncodingsFile = os.path.join(self.configFolder, "cycle_encodings.txt")
		self._load_cycle_encodings()
		self._clamp_active_encoding()
		self.brailleOnly = False
		self.brailleOnlyFile = os.path.join(self.configFolder, "braille_only.txt")
		self._load_braille_only()
		self.markdownNavAutoOff = True
		self.markdownNavAutoOffFile = os.path.join(self.configFolder, "markdown_nav_auto_off.txt")
		self._load_markdown_nav_auto_off()
		self._hold = _braille.MessageHold()
		self.markdownNav = False
		self._markdownNavFocus = None
		InvisinoteSettingsPanel.plugin = self
		settingsDialogs.NVDASettingsDialog.categoryClasses.append(InvisinoteSettingsPanel)

	def _load_paths(self):
		defaultPath = os.path.join(self.configFolder, "notes")
		if not os.path.exists(self.pathsFile):
			with open(self.pathsFile, "w", encoding="utf-8") as f:
				f.write(defaultPath + "\n")
		with open(self.pathsFile, "r", encoding="utf-8") as f:
			self.paths = [line.strip() for line in f if line.strip()]
		if not self.paths:
			self.paths = [defaultPath]
		for path in self.paths:
			os.makedirs(path, exist_ok=True)
		self.currentPathIndex = 0
		self.notesPath = self.paths[0]

	def _load_file_types(self):
		if not os.path.exists(self.fileTypesFile):
			with open(self.fileTypesFile, "w", encoding="utf-8") as f:
				f.write("txt\n")
		with open(self.fileTypesFile, "r", encoding="utf-8") as f:
			self.fileTypes = [line.strip().lstrip(".") for line in f if line.strip()]
		if not self.fileTypes:
			self.fileTypes = ["txt"]

	def _load_encoding(self):
		if os.path.exists(self.encodingFile):
			with open(self.encodingFile, "r", encoding="utf-8") as f:
				value = f.read().strip()
			if value:
				self.encoding = value

	def _load_cycle_encodings(self):
		known = [e[1] for e in _note_encodings()]
		if os.path.exists(self.cycleEncodingsFile):
			with open(self.cycleEncodingsFile, "r", encoding="utf-8") as f:
				stored = {line.strip() for line in f if line.strip()}
			self.cycleEncodings = [c for c in known if c in stored] or list(known)
		else:
			self.cycleEncodings = list(known)

	def _clamp_active_encoding(self):
		if self.encoding not in self.cycleEncodings:
			self.encoding = self.cycleEncodings[0] if self.cycleEncodings else "utf-8"

	def _persist_encoding(self):
		with open(self.encodingFile, "w", encoding="utf-8") as f:
			f.write(self.encoding + "\n")

	def _persist_cycle_encodings(self):
		with open(self.cycleEncodingsFile, "w", encoding="utf-8") as f:
			f.write("\n".join(self.cycleEncodings) + "\n")

	def _load_braille_only(self):
		if os.path.exists(self.brailleOnlyFile):
			with open(self.brailleOnlyFile, "r", encoding="utf-8") as f:
				self.brailleOnly = f.read().strip() == "1"

	def _persist_braille_only(self):
		with open(self.brailleOnlyFile, "w", encoding="utf-8") as f:
			f.write(("1" if self.brailleOnly else "0") + "\n")

	def _load_markdown_nav_auto_off(self):
		if os.path.exists(self.markdownNavAutoOffFile):
			with open(self.markdownNavAutoOffFile, "r", encoding="utf-8") as f:
				self.markdownNavAutoOff = f.read().strip() != "0"

	def _persist_markdown_nav_auto_off(self):
		with open(self.markdownNavAutoOffFile, "w", encoding="utf-8") as f:
			f.write(("1" if self.markdownNavAutoOff else "0") + "\n")

	def event_gainFocus(self, obj, nextHandler):
		# Let NVDA announce the new focus first, so a spoken "off" is not cut off by it.
		nextHandler()
		if not (self.markdownNav and self.markdownNavAutoOff):
			return
		try:
			# Some apps (e.g. Teams) re-fire focus on the same control; that is not a move.
			same = obj == self._markdownNavFocus
		except Exception:
			log.debugWarning("invisinote: could not compare focus objects", exc_info=True)
			same = False
		if not same:
			self._set_markdown_nav(False)

	def _report(self, text):
		# Braille-only keeps note content out of screen shares and recordings: show it in braille,
		# held until the next action, and never speak it.
		if self.brailleOnly:
			try:
				self._hold.show(
					braille.handler,
					text,
					braille.TextRegion,
					key_count=keyboardHandler.keyCounter,
					speech_output=_braille_speech_output_mode(),
				)
			except Exception:
				log.exception("invisinote: could not show braille-only message")
		else:
			ui.message(text)

	def _read_note_file(self, path):
		try:
			with open(path, "r", encoding=self.encoding) as f:
				return f.read()
		except (UnicodeDecodeError, LookupError):
			with open(path, "r", encoding="latin-1") as f:
				return f.read()

	def _load_notes(self):
		if not os.path.isdir(self.notesPath):
			return _("Folder not found")
		self.notes = sorted(
			os.path.join(self.notesPath, f)
			for f in os.listdir(self.notesPath)
			if any(f.endswith("." + ext) for ext in self.fileTypes)
		)
		if self.notes:
			self.currentNoteIndex = 0
			self._load_current_note_lines()
			return _("{} notes.").format(len(self.notes))
		self.currentNoteIndex = 0
		self.currentNoteLines = []
		self.currentLineIndex = 0
		self.currentWordIndex = 0
		self.currentCharIndex = 0
		self.selectionStart = None
		self.selectionEnd = None
		return _("No notes")

	def _load_current_note_lines(self):
		self.selectionStart = None
		self.selectionEnd = None
		if self.notes:
			content = self._read_note_file(self.notes[self.currentNoteIndex])
			self.currentNoteLines = content.splitlines(keepends=True)
			self._set_current_line(0)
		else:
			self.currentNoteLines = []

	def _set_current_line(self, index):
		self.currentLineIndex = index
		self.currentCharIndex = 0
		self.currentWordIndex = 0

	def _current_line(self):
		if self.currentNoteLines and 0 <= self.currentLineIndex < len(self.currentNoteLines):
			return self.currentNoteLines[self.currentLineIndex].rstrip("\n")
		return ""

	def _words_with_indices(self, line):
		return [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\S+", line)]

	def _update_word_index_from_char(self):
		line = self._current_line()
		words = self._words_with_indices(line)
		idx = self.currentCharIndex
		for i, (_, start, end) in enumerate(words):
			if start <= idx < end:
				self.currentWordIndex = i
				return
		self.currentWordIndex = len(words) - 1 if words else 0

	def _get_current_note_content(self):
		if not self.currentNoteLines:
			return None
		return "".join(self.currentNoteLines).strip() or None

	def _selection_text(self):
		if self.selectionStart is None or self.selectionEnd is None:
			return None
		if self.selectionStart <= self.selectionEnd:
			startLine, startChar = self.selectionStart
			endLine, endChar = self.selectionEnd
		else:
			startLine, startChar = self.selectionEnd
			endLine, endChar = self.selectionStart
		if startLine == endLine:
			return self.currentNoteLines[startLine].rstrip("\n")[startChar : endChar + 1]
		parts = [self.currentNoteLines[startLine][startChar:]]
		for i in range(startLine + 1, endLine):
			parts.append(self.currentNoteLines[i])
		parts.append(self.currentNoteLines[endLine].rstrip("\n")[: endChar + 1])
		return "".join(parts)

	@script(description=_("Open the path"))
	def script_open_path(self, gesture):
		subprocess.Popen(f'explorer "{self.notesPath}"', shell=True)
		self._report(_("Opened path"))

	@script(description=_("Open current note"))
	def script_open_note(self, gesture):
		if not self.notes:
			self._report(_("No note to open"))
			return
		path = self.notes[self.currentNoteIndex]
		try:
			_launch.open_for_editing(path)
		except OSError:
			# debugWarning, not exception: a missing note is expected and must not play the error tone.
			log.debugWarning(f"invisinote: could not open note {path!r}", exc_info=True)
			self._report(_("Could not open note"))
		# On success stay silent: the opened app announces its own window title.

	@script(description=_("Open Invisinote settings"))
	def script_open_settings(self, gesture):
		# Opens NVDA's Settings dialog focused on our own category.
		# Intentionally unassigned: users bind their own gesture via Input Gestures.
		wx.CallAfter(
			gui.mainFrame.popupSettingsDialog,
			settingsDialogs.NVDASettingsDialog,
			InvisinoteSettingsPanel,
		)

	def apply_settings(self, paths, file_types, cycle_encodings, braille_only, markdown_nav_auto_off=True):
		self.brailleOnly = bool(braille_only)
		self._persist_braille_only()
		self.markdownNavAutoOff = bool(markdown_nav_auto_off)
		self._persist_markdown_nav_auto_off()
		self.paths = list(paths) or [os.path.join(self.configFolder, "notes")]
		self.currentPathIndex = min(self.currentPathIndex, len(self.paths) - 1)
		self.notesPath = self.paths[self.currentPathIndex]
		with open(self.pathsFile, "w", encoding="utf-8") as f:
			f.write("\n".join(self.paths) + "\n")
		self.fileTypes = list(file_types) or ["txt"]
		with open(self.fileTypesFile, "w", encoding="utf-8") as f:
			f.write("\n".join(self.fileTypes) + "\n")
		self.cycleEncodings = list(cycle_encodings) or ["utf-8"]
		self._persist_cycle_encodings()
		previous = self.encoding
		self._clamp_active_encoding()
		if self.encoding != previous:
			self._persist_encoding()
			if self.notes:
				self._load_current_note_lines()

	def terminate(self):
		try:
			settingsDialogs.NVDASettingsDialog.categoryClasses.remove(InvisinoteSettingsPanel)
		except (ValueError, AttributeError):
			pass
		InvisinoteSettingsPanel.plugin = None
		self._set_markdown_nav(False, cue=False)
		self._hold.close()
		super().terminate()

	@script(description=_("Move to previous folder"))
	def script_previous_folder(self, gesture):
		if self.currentPathIndex > 0:
			self.currentPathIndex -= 1
			self.notesPath = self.paths[self.currentPathIndex]
			folder = os.path.basename(self.notesPath.rstrip("/\\")) or self.notesPath
			self._set_markdown_nav(False)
			self._report(folder + " " + self._load_notes())
		else:
			folder = os.path.basename(self.notesPath.rstrip("/\\")) or self.notesPath
			self._report(_("No previous folder, {}").format(folder))

	@script(description=_("Move to next folder"))
	def script_next_folder(self, gesture):
		if self.currentPathIndex < len(self.paths) - 1:
			self.currentPathIndex += 1
			self.notesPath = self.paths[self.currentPathIndex]
			folder = os.path.basename(self.notesPath.rstrip("/\\")) or self.notesPath
			self._set_markdown_nav(False)
			self._report(folder + " " + self._load_notes())
		else:
			folder = os.path.basename(self.notesPath.rstrip("/\\")) or self.notesPath
			self._report(_("No next folder, {}").format(folder))

	def _mode_cue(self, on):
		# Follow NVDA's "Audio indication of focus and browse modes", like browse mode does.
		# The mode name is not note content, so the spoken form ignores braille-only.
		if config.conf["virtualBuffers"]["passThroughAudioIndication"]:
			wave = "browseMode.wav" if on else "focusMode.wav"
			nvwave.playWaveFile(os.path.join(globalVars.appDir, "waves", wave))
		else:
			ui.message(_("Markdown navigation on") if on else _("Markdown navigation off"))

	def _set_markdown_nav(self, on, cue=True):
		on = bool(on)
		if on == self.markdownNav:
			return
		self.markdownNav = on
		if on:
			self._markdownNavFocus = api.getFocusObject()
			for identifier, name in _MD_GESTURES.items():
				self.bindGesture(identifier, name)
		else:
			self._markdownNavFocus = None
			for identifier in _MD_GESTURES:
				try:
					self.removeGestureBinding(identifier)
				except LookupError:
					pass
		if cue:
			self._mode_cue(on)

	@script(description=_("Toggle Markdown navigation"))
	def script_toggle_markdown_nav(self, gesture):
		if not self.markdownNav and not self.notes:
			self._report(_("No note loaded"))
			return
		self._set_markdown_nav(not self.markdownNav)

	def _md_lines(self):
		if not self.notes:
			self._report(_("No notes"))
			return None
		return self.currentNoteLines

	def _md_move(self, line, char=None):
		if char is None or line != self.currentLineIndex:
			self._set_current_line(line)
		if char is not None:
			self.currentCharIndex = char
			self._update_word_index_from_char()
		self.selectionStart = None
		self.selectionEnd = None

	def _md_apply(self, hit):
		# Line hits read the whole line; inline hits read only the matched text (as upstream).
		self._md_move(hit.line, hit.char)
		text = self._current_line() if hit.char is None else hit.text.rstrip("\r\n")
		self._report(text or _("blank"))

	def _md_element(self, name, direction):
		lines = self._md_lines()
		if lines is None:
			return
		kind, regex = _MD_ELEMENT_INFO[name]
		line, char = self.currentLineIndex, self.currentCharIndex
		if kind == "line":
			hit = _mdnav.find_line(lines, line, direction, regex)
		elif kind == "inline":
			hit = _mdnav.find_inline(lines, line, char, direction, regex)
		elif kind == "block":
			hit = _mdnav.find_block(lines, line, direction, regex)
		else:
			hit = _mdnav.find_code(lines, line, char, direction)
		if hit is None:
			self._report(_md_not_found(name, direction))
		else:
			self._md_apply(hit)

	def _md_boundary(self, direction):
		lines = self._md_lines()
		if lines is None:
			return
		hit = _mdnav.block_boundary(lines, self.currentLineIndex, direction)
		if hit is None:
			self._report(_("Not inside a list, table, or blockquote"))
		else:
			self._md_apply(hit)

	def script_md_block_end(self, gesture):
		self._md_boundary(1)

	def script_md_block_start(self, gesture):
		self._md_boundary(-1)

	def _md_current_link(self):
		if not self.notes:
			return None
		return _mdnav.link_at(self.currentNoteLines, self.currentLineIndex, self.currentCharIndex)

	def _md_link_action(self):
		if not self.notes:
			return None
		return _mdnav.link_action(self.currentNoteLines, self.currentLineIndex, self.currentCharIndex)

	def script_md_activate(self, gesture):
		# Space / Enter on a link. getScript only routes the key here when there is something to
		# follow; otherwise NVDA and the app handle it as if Invisinote weren't there.
		action = self._md_link_action()
		if action is None:
			return
		kind, destination = action
		if kind == "anchor":
			target = _mdnav.anchor_line(self.currentNoteLines, unquote(destination[1:]))
			if target is None:
				self._report(_("No heading found for this link"))
			else:
				self._md_move(target)
				self._report(self._current_line() or _("blank"))
			return
		try:
			os.startfile(destination)
		except OSError:
			log.debugWarning(f"invisinote: unable to open link {destination!r}", exc_info=True)
			self._report(_("Unable to open this link"))

	def script_md_link_destination(self, gesture):
		# NVDA+K on a link. Off a link, getScript leaves the key to NVDA's own command.
		link = self._md_current_link()
		if link is None:
			return
		# Markdown Navigator shows a window on the second press; Invisinote never opens windows.
		if scriptHandler.getLastScriptRepeatCount() < 2:
			self._report(link[2])

	def _md_table_move(self, row_offset, column_offset, to_edge):
		lines = self._md_lines()
		if lines is None:
			return
		result = _mdnav.table_move(
			lines, self.currentLineIndex, self.currentCharIndex, row_offset, column_offset, to_edge
		)
		if result == "not_in_table":
			self._report(_("Not inside a table"))
		elif result == "edge":
			self._report(_("Edge of table"))
		else:
			self._md_move(result.line, result.char)
			self._report(result.text or _("blank"))

	def _md_table_read(self, axis, start_at_first, move):
		lines = self._md_lines()
		if lines is None:
			return
		result = _mdnav.table_read(lines, self.currentLineIndex, self.currentCharIndex, axis, start_at_first)
		if result == "not_in_table":
			self._report(_("Not inside a table"))
			return
		cells, (line, char) = result
		if move:
			self._md_move(line, char)
		self._report(", ".join(text or _("blank") for text in cells))

	def script_md_trap(self, gesture):
		winsound.MessageBeep()

	def getScript(self, gesture):
		script = super().getScript(gesture)
		func = getattr(script, "__func__", None)
		if func is GlobalPlugin.script_md_activate and self._md_link_action() is None:
			# Not on a followable link: let NVDA keep looking (browse mode, the app, ...) so Space
			# and Enter behave normally. Returned before the trap, so they are never blocked.
			return None
		if func is GlobalPlugin.script_md_link_destination and self._md_current_link() is None:
			return None
		if (
			script is None
			and self.markdownNav
			and getattr(gesture, "isCharacter", False)
			and config.conf["virtualBuffers"]["trapNonCommandGestures"]
		):
			# Like Markdown Navigator: block typed characters with no command while the mode is on.
			return self.script_md_trap
		return script

	@script(description=_("Read current note"))
	def script_read_note(self, gesture):
		content = self._get_current_note_content()
		self._report(content if content else _("Empty note"))

	@script(description=_("Copy note"))
	def script_copy_note(self, gesture):
		content = self._get_current_note_content()
		if content:
			api.copyToClip(content)
			self._report(_("Note copied"))
		else:
			self._report(_("Empty note"))

	@script(description=_("Load all notes"))
	def script_load_notes(self, gesture):
		self._set_markdown_nav(False)
		self._report(self._load_notes())

	@script(description=_("Move to next note"))
	def script_next_note(self, gesture):
		if self.notes and self.currentNoteIndex < len(self.notes) - 1:
			self.currentNoteIndex += 1
			self._load_current_note_lines()
			self._report(os.path.basename(self.notes[self.currentNoteIndex]))
		elif self.notes:
			self._report(_("No next note, {}").format(os.path.basename(self.notes[self.currentNoteIndex])))
		else:
			self._report(_("No next note"))

	@script(description=_("Move to previous note"))
	def script_previous_note(self, gesture):
		if self.notes and self.currentNoteIndex > 0:
			self.currentNoteIndex -= 1
			self._load_current_note_lines()
			self._report(os.path.basename(self.notes[self.currentNoteIndex]))
		elif self.notes:
			self._report(
				_("No previous note, {}").format(os.path.basename(self.notes[self.currentNoteIndex]))
			)
		else:
			self._report(_("No previous note"))

	@script(description=_("Move to next line"))
	def script_next_line(self, gesture):
		if self.currentNoteLines and self.currentLineIndex < len(self.currentNoteLines) - 1:
			self._set_current_line(self.currentLineIndex + 1)
		self._report(self._current_line())

	@script(description=_("Move to previous line"))
	def script_previous_line(self, gesture):
		if self.currentNoteLines and self.currentLineIndex > 0:
			self._set_current_line(self.currentLineIndex - 1)
		self._report(self._current_line())

	@script(description=_("Copy current line"))
	def script_copy_line(self, gesture):
		line = self._current_line()
		if line:
			api.copyToClip(line)
			self._report(_("Line copied"))
		else:
			self._report(_("No line to copy"))

	@script(description=_("Move to next character"))
	def script_next_character(self, gesture):
		line = self._current_line()
		# clamp in case a prior selection script set charIndex past end
		self.currentCharIndex = min(self.currentCharIndex, max(0, len(line) - 1))
		if self.currentCharIndex < len(line) - 1:
			self.currentCharIndex += 1
		self._update_word_index_from_char()
		if line:
			char = line[self.currentCharIndex]
			self._report(characterProcessing.processSpeechSymbol(languageHandler.getLanguage(), char))

	@script(description=_("Move to previous character"))
	def script_previous_character(self, gesture):
		line = self._current_line()
		self.currentCharIndex = min(self.currentCharIndex, max(0, len(line) - 1))
		if self.currentCharIndex > 0:
			self.currentCharIndex -= 1
		self._update_word_index_from_char()
		if line:
			char = line[self.currentCharIndex]
			self._report(characterProcessing.processSpeechSymbol(languageHandler.getLanguage(), char))

	@script(description=_("Move to start of line"))
	def script_start_of_line(self, gesture):
		line = self._current_line()
		self.currentCharIndex = 0
		self._update_word_index_from_char()
		if line:
			char = line[self.currentCharIndex]
			self._report(characterProcessing.processSpeechSymbol(languageHandler.getLanguage(), char))

	@script(description=_("Move to end of line"))
	def script_end_of_line(self, gesture):
		line = self._current_line()
		self.currentCharIndex = max(0, len(line) - 1)
		self._update_word_index_from_char()
		if line:
			char = line[self.currentCharIndex]
			self._report(characterProcessing.processSpeechSymbol(languageHandler.getLanguage(), char))

	@script(description=_("Move to next word"))
	def script_next_word(self, gesture):
		words = self._words_with_indices(self._current_line())
		if not words:
			return
		next_idx = next((i for i, (_, start, _) in enumerate(words) if start > self.currentCharIndex), None)
		if next_idx is not None:
			self.currentWordIndex = next_idx
		self.currentCharIndex = words[self.currentWordIndex][1]
		self._report(words[self.currentWordIndex][0])

	@script(description=_("Move to previous word"))
	def script_previous_word(self, gesture):
		words = self._words_with_indices(self._current_line())
		if not words:
			return
		prev_idx = next(
			(i for i in range(len(words) - 1, -1, -1) if words[i][1] < self.currentCharIndex), None
		)
		if prev_idx is not None:
			self.currentWordIndex = prev_idx
		self.currentCharIndex = words[self.currentWordIndex][1]
		self._report(words[self.currentWordIndex][0])

	@script(description=_("Set selection start"))
	def script_set_selection_start(self, gesture):
		if not self.currentNoteLines:
			self._report(_("No notes"))
			return
		self.selectionStart = (self.currentLineIndex, self.currentCharIndex)
		line = self._current_line()
		if line and self.currentCharIndex < len(line):
			char = characterProcessing.processSpeechSymbol(
				languageHandler.getLanguage(), line[self.currentCharIndex]
			)
		else:
			char = _("blank")
		self._report(_("selection start: ") + char)

	@script(description=_("Set selection end, twice to copy"))
	def script_set_selection_end(self, gesture):
		if not self.currentNoteLines:
			self._report(_("No notes"))
			return
		if scriptHandler.getLastScriptRepeatCount() == 0:
			self.selectionEnd = (self.currentLineIndex, self.currentCharIndex)
			line = self._current_line()
			if line and self.currentCharIndex < len(line):
				char = characterProcessing.processSpeechSymbol(
					languageHandler.getLanguage(), line[self.currentCharIndex]
				)
			else:
				char = _("blank")
			self._report(_("selection end: ") + char)
		else:
			text = self._selection_text()
			if text is None:
				self._report(_("no selection"))
			else:
				api.copyToClip(text)
				self._report(_("selection copied"))

	@script(description=_("Clear selection markers"))
	def script_clear_markers(self, gesture):
		self.selectionStart = None
		self.selectionEnd = None
		self._report(_("selection cleared"))

	def _cycle_encoding(self, step):
		cycle = self.cycleEncodings or ["utf-8"]
		if self.encoding in cycle:
			idx = (cycle.index(self.encoding) + step) % len(cycle)
		else:
			idx = 0
		self.encoding = cycle[idx]
		self._persist_encoding()
		if self.notes:
			self._load_current_note_lines()
		self._report(_encoding_label(self.encoding))

	@script(description=_("Cycle note encoding"))
	def script_cycle_encoding(self, gesture):
		self._cycle_encoding(1)

	@script(description=_("Cycle note encoding backwards"))
	def script_cycle_encoding_back(self, gesture):
		self._cycle_encoding(-1)

	@script(description=_("Toggle braille only"))
	def script_toggle_braille_only(self, gesture):
		self.brailleOnly = not self.brailleOnly
		self._persist_braille_only()
		# The mode name is not note content, so it is spoken in both directions.
		ui.message(_("Braille only") if self.brailleOnly else _("Speech and braille"))

	__gestures = {
		"kb:NVDA+ALT+P": "open_path",
		"kb:NVDA+ALT+F": "open_note",
		"kb:NVDA+ALT+E": "cycle_encoding",
		"kb:NVDA+ALT+SHIFT+E": "cycle_encoding_back",
		"kb:NVDA+ALT+B": "toggle_braille_only",
		"kb:NVDA+ALT+[": "previous_folder",
		"kb:NVDA+ALT+]": "next_folder",
		"kb:NVDA+ALT+N": "load_notes",
		"kb:NVDA+ALT+U": "previous_note",
		"kb:NVDA+ALT+O": "next_note",
		"kb:NVDA+ALT+I": "previous_line",
		"kb:NVDA+ALT+K": "next_line",
		"kb:NVDA+ALT+J": "previous_word",
		"kb:NVDA+ALT+L": "next_word",
		"kb:NVDA+ALT+,": "previous_character",
		"kb:NVDA+ALT+.": "next_character",
		"kb:NVDA+ALT+H": "start_of_line",
		"kb:NVDA+ALT+'": "end_of_line",
		"kb:NVDA+ALT+SHIFT+A": "read_note",
		"kb:NVDA+ALT+SPACE": "toggle_markdown_nav",
		"kb:NVDA+ALT+A": "copy_note",
		"kb:NVDA+ALT+;": "copy_line",
		"kb:NVDA+ALT+F9": "set_selection_start",
		"kb:NVDA+ALT+F10": "set_selection_end",
		"kb:NVDA+ALT+BACKSPACE": "clear_markers",
	}


def _make_md_element_script(name, direction):
	# Undecorated on purpose: these are bound only while Markdown navigation is on,
	# so they must not appear in Input Gestures as permanent global commands.
	def md_script(self, gesture):
		self._md_element(name, direction)

	return md_script


def _make_md_table_move_script(row_offset, column_offset, to_edge):
	def md_script(self, gesture):
		self._md_table_move(row_offset, column_offset, to_edge)

	return md_script


def _make_md_table_read_script(axis, start_at_first, move):
	def md_script(self, gesture):
		self._md_table_read(axis, start_at_first, move)

	return md_script


for _name, _key, _kind, _pattern in _MD_ELEMENTS:
	setattr(GlobalPlugin, f"script_md_{_name}_next", _make_md_element_script(_name, 1))
	setattr(GlobalPlugin, f"script_md_{_name}_previous", _make_md_element_script(_name, -1))
for _name, (_gesture, _rows, _columns, _edge) in _MD_TABLE_MOVES.items():
	setattr(GlobalPlugin, f"script_md_table_{_name}", _make_md_table_move_script(_rows, _columns, _edge))
for _name, (_gesture, _axis, _first, _move) in _MD_TABLE_READS.items():
	setattr(GlobalPlugin, f"script_md_table_{_name}", _make_md_table_read_script(_axis, _first, _move))
del _name, _key, _kind, _pattern, _gesture, _rows, _columns, _edge, _axis, _first, _move
